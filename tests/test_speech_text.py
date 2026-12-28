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


def test_a_list_is_not_read_out():
    text = ("Life expectancy rose in both countries between 1970 and 2023:\n"
            "- Nigeria: from 40.0\n- USA: from 70.7")
    assert speech_chunks(text, "chart") == [
        "Life expectancy rose in both countries between nineteen seventy and twenty twenty-three.",
        "The full details are on screen."]


def test_sentences_come_one_by_one_up_to_the_limit():
    text = " ".join(f"Sentence number {i} is here." for i in range(1, 60))
    chunks = speech_chunks(text, "text")
    assert chunks[0] == "Sentence number one is here." and 1 < len(chunks) < 59
    assert speech_chunks("Something went wrong.", "error") == [] and speech_chunks("", "text") == []
