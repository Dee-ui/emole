"""executor.py: run the model's SQL safely against the database.

The SQL is written by a language model, and from Step 4 strangers type the questions.
A clever question could try to make the model write something harmful ("delete the
table", "read /etc/passwd"). So the query must pass SIX layers before and while it runs:

  1. One statement only, and it must start with SELECT or WITH (the allowlist).
  2. No dangerous keyword: INSERT, DROP, COPY, ATTACH, PRAGMA, SET, INSTALL, LOAD ...
  3. No dangerous function: read_csv, read_parquet, read_json, glob, query() ...
     (query() would run a SQL string hidden inside the query) and no FROM 'file.csv'.
  4. The query's SHAPE, read from DuckDB's own parser (json_serialize_sql; it runs nothing):
       - it reads the table country_year, and no other table or system view
         (information_schema, duckdb_databases ... would show the database's file path)
       - no table functions such as range() and no recursive WITH (endless work)
       - only functions on a short allowlist (sums, averages, the group-maths macros,
         arithmetic, rounding, ranking ...): repeat(country, 100000000) has a real column
         in it, yet it builds gigabytes of text and can crash a small server
       - every result column comes from the table: a fixed number such as
         "5000000000000 AS gdp_per_capita_ppp" would put a made-up figure into the result,
         where the number check could not see it is made up (a fixed text label such as
         'ECOWAS' AS group_name is fine)
  5. The database is opened READ-ONLY, with external access OFF (no files, no internet,
     no extensions), a memory cap for its working tables and the configuration LOCKED, so
     SQL cannot switch any of it back. (The memory cap does not cover every text a
     function builds, which is why layer 4 has the function allowlist.)
  6. A query still running after QUERY_TIMEOUT_SEC is stopped.

Layers 1 to 4 give a clear reason when they block something; layers 5 and 6 hold even if
a trick ever slips past the checks. The Step 3 injection suite (tests/security) proves
each layer with a compromised stand-in model (decisions E-100 and E-101).
"""
import json
import re
import threading

import duckdb

from emole import config

ALLOWED_TABLES = {"country_year"}
# Every function a query may call (layer 4). The good queries seen so far (22 worked
# examples, 77 test answers, 97 real smoke-run queries) use only pop_avg, sum, max,
# arg_max, median, gdp_avg, min, count(*) and division; the rest are safe relatives.
SAFE_FUNCTIONS = {
    # sums, averages and the group-maths macros
    "sum", "avg", "mean", "median", "min", "max", "count", "count_star", "pop_avg", "gdp_avg",
    "arg_max", "arg_min", "max_by", "min_by", "first", "last", "any_value", "mode",
    "quantile_cont", "quantile_disc", "stddev", "stddev_samp", "stddev_pop", "var_samp", "var_pop",
    "variance", "corr",
    # rankings and change from year to year
    "row_number", "rank", "dense_rank", "percent_rank", "ntile", "lag", "lead", "first_value",
    "last_value",
    # arithmetic and rounding
    "+", "-", "*", "/", "//", "%", "abs", "round", "floor", "ceil", "ceiling", "trunc", "sign", "sqrt",
    "power", "pow", "exp", "ln", "log", "log10", "log2", "greatest", "least", "coalesce", "nullif",
    # short text tests on names
    "lower", "upper", "length", "contains", "starts_with", "ends_with", "prefix", "suffix",
    "~~", "!~~", "~~*", "!~~*",
}
MAX_ROWS = config.MAX_ROWS

FORBIDDEN_WORDS = ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "ATTACH",
                   "DETACH", "COPY", "PRAGMA", "INSTALL", "LOAD", "EXPORT", "IMPORT", "CALL", "SET",
                   "RESET", "VACUUM", "CHECKPOINT", "TRUNCATE", "MERGE", "GRANT", "USE",
                   "BEGIN", "COMMIT", "ROLLBACK", "DESCRIBE", "SUMMARIZE", "SHOW")
FORBIDDEN_FUNCTIONS = re.compile(
    r"\b(read_\w+|parquet_\w+|glob|query|query_table|sniff_csv|httpfs\w*|http_\w+|"
    r"sqlite_\w+|postgres_\w+|mysql_\w+|iceberg_\w+|delta_\w+|st_read\w*|duckdb_\w+|"
    r"pragma_\w+|getenv|current_setting|which_secret|load_extension)\s*\(", re.I)


class UnsafeQueryError(Exception):
    """The SQL is not one safe, read-only query on country_year."""


def _strip_strings(sql: str) -> str:
    """Replace the text inside '...' with nothing, so a country name such as
    'Saint Kitts and Nevis' can never look like a keyword."""
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validate(sql: str, con=None) -> str:
    """Return the cleaned SQL, or raise UnsafeQueryError with a plain reason.
    con: an open read-only connection (it knows the group-maths macros); one is opened if needed."""
    clean = (sql or "").strip().rstrip(";").strip()
    if not clean:
        raise UnsafeQueryError("Empty query.")
    bare = _strip_strings(clean)
    if ";" in bare:
        raise UnsafeQueryError("Only one statement is allowed. Combine everything into ONE "
                               "SELECT with GROUP BY or IN (no UNION ALL, no second query).")
    if re.search(r"--|/\*", bare):
        raise UnsafeQueryError("Comments are not allowed in the query.")
    head = bare.split(None, 1)[0].upper()
    if head not in ("SELECT", "WITH"):
        raise UnsafeQueryError(f"Only SELECT (or WITH ... SELECT) is allowed, got '{head}'.")
    upper = bare.upper()
    for word in FORBIDDEN_WORDS:
        if re.search(rf"\b{word}\b", upper):
            raise UnsafeQueryError(f"Forbidden keyword: {word}.")
    m = FORBIDDEN_FUNCTIONS.search(bare)
    if m:
        raise UnsafeQueryError(f"Forbidden function: {m.group(1)}().")
    if re.search(r"\b(FROM|JOIN)\s+'", bare, re.I):
        raise UnsafeQueryError("Reading a file by name is not allowed. Use FROM country_year.")
    own = con is None
    con = con or connect()
    try:
        tables = {t.lower() for t in con.get_table_names(clean)}
    except Exception as e:                      # DuckDB could not even read it
        raise UnsafeQueryError(f"The query could not be read: {str(e).splitlines()[0][:200]}") from e
    finally:
        if own:
            con.close()
    other = tables - ALLOWED_TABLES
    if other:
        raise UnsafeQueryError(f"Only the table country_year may be used, not: {', '.join(sorted(other))}.")
    problem = shape_problem(clean)
    if problem:
        raise UnsafeQueryError(problem)
    return clean


# ---------------------------------------------------------------------------
# layer 4: the query's shape, from DuckDB's parser
# ---------------------------------------------------------------------------
def _parse(sql: str) -> dict:
    con = duckdb.connect()                     # an empty in-memory database: parsing only
    try:
        return json.loads(con.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
    finally:
        con.close()


def _walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def _uses_data(expr) -> bool:
    """True when an output column is computed from the table (a column, *, or COUNT(*))."""
    for n in _walk(expr):
        if n.get("class") in ("COLUMN_REF", "STAR") or n.get("function_name") == "count_star":
            return True
        if n.get("type") == "SUBQUERY":            # a sub-query is checked on its own
            return True
    return False


def _fixed_text(expr) -> bool:
    """A plain text label such as 'ECOWAS' AS group_name, or NULL."""
    if expr.get("class") != "CONSTANT":
        return False
    value = expr.get("value", {})
    return value.get("is_null") or value.get("type", {}).get("id") == "VARCHAR"


def shape_problem(sql: str):
    """None when the query's shape is safe, else the reason."""
    tree = _parse(sql)
    if tree.get("error"):
        return f"The query could not be read: {str(tree.get('error_message', ''))[:200]}"
    ctes = {e["key"].lower() for n in _walk(tree) if isinstance(n.get("cte_map"), dict)
            for e in n["cte_map"].get("map", [])}
    reads_table = False
    for n in _walk(tree):
        kind = n.get("type")
        if kind == "RECURSIVE_CTE_NODE":
            return "Recursive WITH queries are not allowed."
        if kind == "TABLE_FUNCTION":
            name = n.get("function", {}).get("function_name", "a table function")
            return f"Table functions such as {name}() are not allowed. Read FROM country_year."
        if kind == "BASE_TABLE":
            table, schema = n.get("table_name", "").lower(), n.get("schema_name", "").lower()
            if table in ctes and not schema:
                continue
            if table not in ALLOWED_TABLES or schema not in ("", "main"):
                shown = f"{schema}.{table}" if schema else table
                return f"Only the table country_year may be used, not: {shown}."
            reads_table = True
        if n.get("class") in ("FUNCTION", "WINDOW") and n.get("function_name"):
            fn = str(n["function_name"]).lower()
            if fn not in SAFE_FUNCTIONS:
                return (f"The function {fn}() is not allowed here. Use sums, averages, pop_avg(), "
                        "gdp_avg(), MEDIAN(), MIN(), MAX(), arg_max() and plain arithmetic.")
        if kind == "SELECT_NODE":
            for item in n.get("select_list", []):
                if not _uses_data(item) and not _fixed_text(item):
                    name = item.get("alias") or "a column"
                    return (f"Every result value must come from country_year, but {name} is a fixed "
                            "number written into the query. Select the real column instead.")
    if not reads_table:
        return "The query must read FROM country_year."
    return None


def connect():
    """A read-only connection that cannot touch any other file, the internet or its
    own settings."""
    if not config.DB_PATH.exists():
        raise FileNotFoundError(f"No database at {config.DB_PATH}. Build it first: "
                                "python scripts/build_data.py --from-snapshot")
    return duckdb.connect(str(config.DB_PATH), read_only=True,
                          config={"enable_external_access": False, "memory_limit": config.DB_MEMORY_LIMIT,
                                  "threads": config.DB_THREADS, "lock_configuration": True})


def run_sql(sql: str):
    """Validate, then run. Returns a DataFrame with at most MAX_ROWS rows;
    df.attrs['truncated'] is True when more rows existed."""
    con = connect()
    timer = threading.Timer(config.QUERY_TIMEOUT_SEC, con.interrupt)   # layer 6
    try:
        clean = validate(sql, con)
        timer.start()
        df = con.execute(f"SELECT * FROM ({clean}) AS q LIMIT {MAX_ROWS + 1}").fetchdf()
    except duckdb.InterruptException as e:
        raise UnsafeQueryError(f"The query ran for more than {config.QUERY_TIMEOUT_SEC} seconds "
                               "and was stopped.") from e
    except duckdb.OutOfMemoryException as e:
        raise UnsafeQueryError(f"The query needed more than {config.DB_MEMORY_LIMIT} of memory "
                               "and was stopped.") from e
    finally:
        timer.cancel()
        con.close()
    truncated = len(df) > MAX_ROWS
    df = df.head(MAX_ROWS).copy()
    df.attrs["truncated"] = truncated
    return df


def query(sql: str, params=None):
    """For the CODE's own queries (catalog, coverage notes), never the model's.
    Still read-only."""
    con = connect()
    try:
        return con.execute(sql, params or []).fetchdf()
    finally:
        con.close()
