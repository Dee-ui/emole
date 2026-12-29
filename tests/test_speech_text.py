"""What she says aloud (web/speech_text.py, Step 4 group 3). The screen keeps the exact figures."""
from web.speech_text import speech_chunks, to_speech


def test_numbers_years_and_codes_become_words():
    assert to_speech("Nigeria had a population of 227,882,945 in 2023.") == (
        "Nigeria had a population of about two hundred and twenty-seven point nine million "
        "in twenty twenty-three.")
    assert to_speech("36.5% of people used the internet.") == (
        "thirty-six point five percent of people used the internet.")
    assert to_speech("GDP growth was -2.9% in 2020.") == (
        "G D P growth was minus two point nine percent in twenty twenty.")
    assert to_speech("9,490 departures") == "nine thousand, four hundred and ninety departures"
    assert "C O two" in to_speech("CO2 per person")
    assert to_speech("Kenya vs. Ghana") == "Kenya versus Ghana"


def test_her_name_is_left_for_the_voice_to_say():
    """Kokoro says it from the approved sounds; the page swaps in the respelling for browser voices."""
    assert "Emolé" in to_speech("Hello! I'm Emolé, an expert on Movement, Output, Life and Energy.")


def test_a_list_is_read_out_as_sentences():
    """The Step 4 close-out (E-167): every line is said, not "the full details are on screen"."""
    text = ("Life expectancy rose in both countries between 1970 and 2023:\n"
            "- Nigeria: from 40.0\n- USA: from 70.7\nIn 2023, the USA was highest.")
    assert speech_chunks(text, "chart") == [
        "Life expectancy rose in both countries between nineteen seventy and twenty twenty-three.",
        "Nigeria, from forty.", "U S A, from seventy point seven.",
        "In twenty twenty-three, the U S A was highest."]


def test_notes_are_read_after_the_answer():
    chunks = speech_chunks("Egypt carried the most.", "chart",
                           ["Aviation figures count airlines registered in a country."])
    assert chunks == ["Egypt carried the most.",
                      "A note: Aviation figures count airlines registered in a country."]


def test_the_list_of_measures_is_read_by_heading_with_names_only():
    text = ("I hold 3 measures. Each has its own newest year:\nMovement (M)\n"
            "- Air passengers: newest year 2023, 149 countries\n"
            "- Internet users, % of population: newest year 2025, 182 countries\n"
            "Energy (É)\n- CO2 per person, tonnes per person: newest year 2025, 219 countries\n"
            "Ask about any of these.")
    assert speech_chunks(text, "chat") == [
        "I hold three measures.", "Each has its own newest year.",
        "Movement: air passengers and internet users.", "Energy: C O two per person.",
        "Ask about any of these."]


def test_a_very_long_list_is_cut_short():
    text = "Population in 2023:\n" + "\n".join(f"- Place {i}: {i}" for i in range(1, 21))
    chunks = speech_chunks(text, "chart")
    assert chunks[-1] == "And ten more, on screen." and len(chunks) == 12


def test_sentences_come_one_by_one_up_to_the_limit():
    text = " ".join(f"Sentence number {i} is here." for i in range(1, 60))
    chunks = speech_chunks(text, "text")
    assert chunks[0] == "Sentence number one is here." and 1 < len(chunks) < 59
    assert speech_chunks("Something went wrong.", "error") == [] and speech_chunks("", "text") == []
