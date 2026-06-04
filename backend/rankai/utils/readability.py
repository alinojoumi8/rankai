import re


def count_syllables(word: str) -> int:
    word = word.lower().strip(".,!?;:")
    if not word:
        return 0
    vowels = "aeiouy"
    count = 0
    prev_vowel = False
    for char in word:
        is_vowel = char in vowels
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel
    # silent e
    if word.endswith("e") and count > 1:
        count -= 1
    return max(1, count)


def sentence_count(text: str) -> int:
    sentences = re.split(r"[.!?]+", text)
    return max(1, sum(1 for s in sentences if s.strip()))


def word_count(text: str) -> int:
    return len(text.split())


def syllable_count(text: str) -> int:
    return sum(count_syllables(w) for w in text.split())


def flesch_reading_ease(text: str) -> float:
    words = word_count(text)
    sentences = sentence_count(text)
    syllables = syllable_count(text)
    if words == 0 or sentences == 0:
        return 0.0
    return 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)


def gunning_fog(text: str) -> float:
    words = word_count(text)
    sentences = sentence_count(text)
    complex_words = sum(1 for w in text.split() if count_syllables(w) >= 3)
    if words == 0 or sentences == 0:
        return 0.0
    return 0.4 * ((words / sentences) + 100 * (complex_words / words))


def reading_level(flesch: float) -> str:
    if flesch >= 90:
        return "Very Easy"
    elif flesch >= 80:
        return "Easy"
    elif flesch >= 70:
        return "Fairly Easy"
    elif flesch >= 60:
        return "Standard"
    elif flesch >= 50:
        return "Fairly Difficult"
    elif flesch >= 30:
        return "Difficult"
    else:
        return "Very Difficult"
