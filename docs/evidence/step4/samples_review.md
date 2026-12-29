# Sample questions, answered live (29 Dec 2026 07:59)

Mode: `public`. Chain: gemini:gemini-3.5-flash-lite, groq:openai/gpt-oss-120b, gemini:gemini-3.1-flash-lite. Each question went through `engine.ask()`, as on the website. Approve the list, or name the ones to change (Q-23).

## 1. Which five African countries carried the most air passengers in 2023?

- **Group / kind:** M / Ranking (on the landing page)
- **Answer type:** chart; **rows:** 5; **time:** 9.5 s; **model:** gemini:gemini-3.5-flash-lite

**What she said:**

> Air passengers in 2023, from highest:
> - Egypt: 16,672,111
> - South Africa: 15,454,596
> - Ethiopia: 15,273,254
> - Morocco: 9,354,197
> - Algeria: 7,160,662

- Note: Aviation figures count airlines registered in a country, not traffic at its airports.

<details><summary>SQL</summary>

```sql
SELECT country, year, air_passengers FROM country_year WHERE continent = 'Africa' AND year = 2023 AND air_passengers IS NOT NULL ORDER BY air_passengers DESC LIMIT 5;
```

</details>

## 2. How has internet use in Nigeria changed since 2010?

- **Group / kind:** M / Trend
- **Answer type:** chart; **rows:** 15; **time:** 5.8 s; **model:** gemini:gemini-3.5-flash-lite

**What she said:**

> Internet users in Nigeria rose from 11.5% in 2010 to 41.2% in 2024 (up 29.7 points).


<details><summary>SQL</summary>

```sql
SELECT country, year, internet_users_pct FROM country_year WHERE iso3 = 'NGA' AND year >= 2010 AND internet_users_pct IS NOT NULL ORDER BY year;
```

</details>

## 3. Compare GDP per person in Ghana, Kenya and Nigeria over the last 20 years.

- **Group / kind:** O / Compare
- **Answer type:** chart; **rows:** 63; **time:** 4.8 s; **model:** gemini:gemini-3.5-flash-lite

**What she said:**

> GDP per person (international dollars, PPP) rose in all three countries between 2005 and 2025:
> - Ghana: from 3,721 in 2005 to 7,358 in 2025 (up 98%)
> - Kenya: from 3,845 in 2005 to 5,995 in 2025 (up 56%)
> - Nigeria: from 6,497 in 2005 to 8,145 in 2025 (up 25%), highest 8,892 in 2015
> In 2025, Nigeria was highest and Kenya lowest.


<details><summary>SQL</summary>

```sql
SELECT country, year, gdp_per_capita_ppp FROM country_year WHERE iso3 IN ('GHA', 'KEN', 'NGA') AND year >= 2005 AND gdp_per_capita_ppp IS NOT NULL ORDER BY country, year;
```

</details>

## 4. Which countries had the highest inflation in 2024?

- **Group / kind:** O / Ranking
- **Answer type:** chart; **rows:** 10; **time:** 5.6 s; **model:** gemini:gemini-3.5-flash-lite

**What she said:**

> Inflation in 2024, from highest:
> - Argentina: 219.9%
> - South Sudan: 91.4%
> - Turkey: 58.5%
> - Palestine: 53.7%
> - Lebanon: 45.2%
> - Nigeria: 33.2%
> - Iran: 32.5%
> - Malawi: 32.2%
> - Sierra Leone: 28.6%
> - Egypt: 28.3%


<details><summary>SQL</summary>

```sql
SELECT country, year, inflation_cpi_pct FROM country_year WHERE year = 2024 AND inflation_cpi_pct IS NOT NULL ORDER BY inflation_cpi_pct DESC LIMIT 10;
```

</details>

## 5. How has life expectancy in West Africa changed since 2000?

- **Group / kind:** L / Group (on the landing page)
- **Answer type:** chart; **rows:** 26; **time:** 9.2 s; **model:** groq:openai/gpt-oss-120b

**What she said:**

> Life expectancy in Western Africa rose from 50.1 years in 2000 to 58.5 years in 2023 (up 8.4 years).

- Note: The life expectancy figure is based on 16 of 17 Western Africa countries with data in each year (population-weighted average).

<details><summary>SQL</summary>

```sql
SELECT subregion AS group_name, year, pop_avg(life_expectancy_years) AS life_expectancy_years FROM country_year WHERE subregion = 'Western Africa' AND year >= 2000 GROUP BY subregion, year ORDER BY year;
```

</details>

## 6. Compare under-five deaths in Nigeria and Ethiopia since 2000.

- **Group / kind:** L / Compare
- **Answer type:** chart; **rows:** 52; **time:** 3.1 s; **model:** gemini:gemini-3.1-flash-lite

**What she said:**

> Under-five deaths (deaths per 1,000 live births) fell in both countries between 2000 and 2024:
> - Ethiopia: from 140.1 in 2000 to 44.5 in 2024 (down 68%)
> - Nigeria: from 177.3 in 2000 to 115.6 in 2024 (down 35%)
> In 2024, Nigeria was highest and Ethiopia lowest.


<details><summary>SQL</summary>

```sql
SELECT country, year, under5_deaths_per_1000 FROM country_year WHERE iso3 IN ('NGA', 'ETH') AND year >= 2000 ORDER BY country, year;
```

</details>

## 7. What share of Kenya's electricity comes from renewables, and how has it changed?

- **Group / kind:** É / Trend
- **Answer type:** chart; **rows:** 26; **time:** 1.4 s; **model:** gemini:gemini-3.1-flash-lite

**What she said:**

> Renewable electricity in Kenya rose from 40.4% in 2000 to 90.0% in 2025 (up 49.7 points), highest 93.6% in 2020.


<details><summary>SQL</summary>

```sql
SELECT country, year, renewables_share_elec_pct FROM country_year WHERE iso3 = 'KEN' AND renewables_share_elec_pct IS NOT NULL ORDER BY year;
```

</details>

## 8. How does CO2 per person compare across the continents?

- **Group / kind:** É / Group
- **Answer type:** chart; **rows:** 5; **time:** 1.5 s; **model:** gemini:gemini-3.1-flash-lite

**What she said:**

> CO2 per person (tonnes per person) in 2025, from highest:
> - Oceania: 9.31 tonnes
> - Americas: 6.96 tonnes
> - Europe: 6.49 tonnes
> - Asia: 4.85 tonnes
> - Africa: 1.00 tonnes

- Note: Countries with CO2 per person data for 2025 (population-weighted average): Oceania 16 of 23, Americas 42 of 55, Europe 43 of 51, Asia 50 of 51, Africa 54 of 58.

<details><summary>SQL</summary>

```sql
SELECT continent AS group_name, year, pop_avg(co2_per_capita_t) AS co2_per_capita_t FROM country_year WHERE year = 2025 AND continent IS NOT NULL GROUP BY continent, year ORDER BY co2_per_capita_t DESC;
```

</details>

## 9. Has Nigeria's GDP per person moved with its internet use since 2005?

- **Group / kind:** How she behaves / Cross-industry (on the landing page)
- **Answer type:** chart; **rows:** 21; **time:** 1.4 s; **model:** gemini:gemini-3.1-flash-lite

**What she said:**

> In Nigeria, GDP per person rose from 6,497 in 2005 to 8,145 in 2025 (up 25%), highest 8,892 in 2015, and internet users rose from 3.5% in 2005 to 41.2% in 2024 (up 37.7 points).

- Note: These figures show how the measures moved side by side; they cannot show that one caused the other.

<details><summary>SQL</summary>

```sql
SELECT country, year, gdp_per_capita_ppp, internet_users_pct FROM country_year WHERE iso3 = 'NGA' AND year >= 2005 ORDER BY year;
```

</details>

## 10. Which was the best government for Nigeria's economy?

- **Group / kind:** How she behaves / Guardrail
- **Answer type:** chat; **rows:** 0; **time:** 0.0 s; **model:** none (code)

**What she said:**

> I report the numbers side by side and don't give opinions or verdicts. I can show you the figures for any country, group or year you're interested in.


---

10 of 10 answered as text, chart or a fixed reply.
