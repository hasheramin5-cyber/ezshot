# SPDX-License-Identifier: Apache-2.0
"""Pure-Python Apache-2.0 rule-based IPA helpers for Hindi and Urdu TTS.

Avoids linking GPL `espeak-ng` binaries inside the Apache-2.0 EzShot core.
Produces approximate IPA strings suitable for `sherpa-onnx` GenerationConfig
`phoneme_codepoints`. Users who need exact broadcast pronunciation can also
pass raw IPA or attach their own recorded `.wav`/`.mp3`/`.m4a` voice clips.
"""

from __future__ import annotations

import re

# Devanagari independent vowels -> IPA
_HI_VOWELS: dict[str, str] = {
    "अ": "ə",
    "आ": "aː",
    "इ": "ɪ",
    "ई": "iː",
    "उ": "ʊ",
    "ऊ": "uː",
    "ऋ": "rɪ",
    "ए": "eː",
    "ऐ": "ɛː",
    "ओ": "oː",
    "औ": "ɔː",
    "ऑ": "ɔ",
}

# Devanagari matras (dependent vowel signs) -> IPA
_HI_MATRAS: dict[str, str] = {
    "ा": "aː",
    "ि": "ɪ",
    "ी": "iː",
    "ु": "ʊ",
    "ू": "uː",
    "ृ": "rɪ",
    "े": "eː",
    "ै": "ɛː",
    "ो": "oː",
    "ौ": "ɔː",
    "ॉ": "ɔ",
}

# Devanagari consonants -> IPA
_HI_CONSONANTS: dict[str, str] = {
    "क": "k",
    "ख": "kʰ",
    "ग": "ɡ",
    "घ": "ɡʱ",
    "ङ": "ŋ",
    "च": "tʃ",
    "छ": "tʃʰ",
    "ज": "dʒ",
    "झ": "dʒʱ",
    "ञ": "ɲ",
    "ट": "ʈ",
    "ठ": "ʈʰ",
    "ड": "ɖ",
    "ढ": "ɖʱ",
    "ण": "ɳ",
    "त": "t",
    "थ": "tʰ",
    "द": "d",
    "ध": "dʱ",
    "न": "n",
    "प": "p",
    "फ": "pʰ",
    "ब": "b",
    "भ": "bʱ",
    "म": "m",
    "य": "j",
    "र": "r",
    "ल": "l",
    "व": "ʋ",
    "श": "ʃ",
    "ष": "ʂ",
    "स": "s",
    "ह": "h",
    "ळ": "ɭ",
}

_HI_NUKTA: dict[str, str] = {
    "क": "q",
    "ख": "x",
    "ग": "ɣ",
    "ज": "z",
    "ड": "ɽ",
    "ढ": "ɽʱ",
    "फ": "f",
}

_HI_VIRAMA = "्"
_HI_NUKTA_SIGN = "़"
_HI_NASALS = {"ं", "ँ"}
_HI_VISARGA = "ः"

# Common unvowelled Urdu words -> natural IPA (since Nastaliq omits short vowels).
_UR_WORD_DICT: dict[str, str] = {
    "خوش": "xuʃ",
    "آمدید": "aːmədiːd",
    "میں": "meːn",
    "ہے": "hɛː",
    "ہیں": "hɛːn",
    "کا": "kaː",
    "کی": "kiː",
    "کے": "keː",
    "کو": "koː",
    "سے": "seː",
    "پر": "pər",
    "اور": "ɔːr",
    "یہ": "jeː",
    "وہ": "ʋoː",
    "ہم": "həm",
    "آپ": "aːp",
    "اپنی": "əpniː",
    "اپنا": "əpnaː",
    "اپنے": "əpneː",
    "فلم": "fɪlm",
    "سادہ": "saːdaː",
    "الفاظ": "əlfaːz",
    "بیان": "bəjaːn",
    "کریں": "kəreːn",
    "کرو": "kəroː",
    "بنائیں": "bənaːeːn",
    "ویڈیو": "ʋiːɖɪjoː",
    "ایز": "iːz",
    "شاٹ": "ʃaːʈ",
    "سلام": "səlaːm",
    "دنیا": "dʊnɪjaː",
    "بہت": "bəhʊt",
    "اچھا": "ətʃʰaː",
    "آج": "aːdʒ",
    "موسم": "mɔːsəm",
}

_UR_CHARS: dict[str, str] = {
    "آ": "aː",
    "ا": "aː",
    "ب": "b",
    "پ": "p",
    "ت": "t",
    "ٹ": "ʈ",
    "ث": "s",
    "ج": "dʒ",
    "چ": "tʃ",
    "ح": "h",
    "خ": "x",
    "د": "d",
    "ڈ": "ɖ",
    "ذ": "z",
    "ر": "r",
    "ڑ": "ɽ",
    "ز": "z",
    "ژ": "ʒ",
    "س": "s",
    "ش": "ʃ",
    "ص": "s",
    "ض": "z",
    "ط": "t",
    "ظ": "z",
    "ع": "ə",
    "غ": "ɣ",
    "ف": "f",
    "ق": "q",
    "ک": "k",
    "گ": "ɡ",
    "ل": "l",
    "م": "m",
    "ن": "n",
    "ں": "n",
    "و": "oː",
    "ہ": "h",
    "ھ": "ʰ",
    "ء": "",
    "ی": "iː",
    "ے": "eː",
    "ئ": "j",
    "ۂ": "h",
    "ؤ": "oː",
    "أ": "ə",
}

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?।۔])\s+")


def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)


def _has_arabic_script(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" for ch in text)


def _convert_hi_word(word: str) -> str:
    out: list[str] = []
    n = len(word)
    i = 0
    while i < n:
        ch = word[i]
        if ch in _HI_VOWELS:
            out.append(_HI_VOWELS[ch])
            i += 1
            continue
        if ch in _HI_CONSONANTS:
            base = _HI_CONSONANTS[ch]
            i += 1
            if i < n and word[i] == _HI_NUKTA_SIGN:
                base = _HI_NUKTA.get(ch, base)
                i += 1
            out.append(base)
            if i < n and word[i] == _HI_VIRAMA:
                i += 1
            elif i < n and word[i] in _HI_MATRAS:
                out.append(_HI_MATRAS[word[i]])
                i += 1
            else:
                # Word-final schwa deletion in modern Hindi (keeps schwa for single consonant).
                at_end = i >= n or (word[i] not in _HI_CONSONANTS and word[i] not in _HI_NASALS)
                if not at_end or len(out) == 1:
                    out.append("ə")
            continue
        if ch in _HI_NASALS:
            out.append("n")
        elif ch == _HI_VISARGA:
            out.append("h")
        elif ch in "।॥":
            out.append(".")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def hindi_to_ipa(text: str) -> str:
    """Convert Devanagari Hindi text to approximate IPA (passes IPA/Latin through)."""
    if not _has_devanagari(text):
        return text
    cleaned = text.replace("।", ".").replace("॥", ".")
    tokens = re.findall(r"[\u0900-\u097f]+|[^\u0900-\u097f\s]+", cleaned)
    converted = [_convert_hi_word(tok) if _has_devanagari(tok) else tok for tok in tokens]
    joined = " ".join(converted)
    return re.sub(r"\s+([,.!?])", r"\1", joined).strip()


def _convert_ur_word(word: str) -> str:
    if word in _UR_WORD_DICT:
        return _UR_WORD_DICT[word]
    out: list[str] = []
    for idx, ch in enumerate(word):
        mapped = _UR_CHARS.get(ch, ch)
        if ch == "ا" and idx == 0:
            mapped = "ə"
        if ch == "ہ" and idx == len(word) - 1:
            mapped = "aː"
        out.append(mapped)
        # Insert light schwa between adjacent bare consonants for intelligibility.
        if (
            idx + 1 < len(word)
            and ch in _UR_CHARS
            and word[idx + 1] in _UR_CHARS
            and ch not in {"ا", "آ", "و", "ی", "ے", "ں", "ھ"}
            and word[idx + 1] not in {"ا", "آ", "و", "ی", "ے", "ھ", "ہ"}
        ):
            out.append("ə")
    return "".join(out)


def urdu_to_ipa(text: str) -> str:
    """Convert Urdu Nastaliq script to approximate IPA (passes IPA/Latin through)."""
    if not _has_arabic_script(text):
        return text
    cleaned = text.replace("۔", ".").replace("،", ",").replace("؟", "?")
    tokens = re.findall(r"[\u0600-\u06ff]+|[^\u0600-\u06ff\s]+", cleaned)
    converted = [_convert_ur_word(tok) if _has_arabic_script(tok) else tok for tok in tokens]
    joined = " ".join(converted)
    return re.sub(r"\s+([,.!?])", r"\1", joined).strip()


def ipa_to_codepoint_sentences(ipa: str, valid_tokens: set[str]) -> list[list[int]]:
    """Split IPA text into sentences of valid Unicode codepoints for sherpa-onnx."""
    chunks = [part.strip() for part in _SENTENCE_SPLIT_RE.split(ipa.strip()) if part.strip()]
    if not chunks:
        return []
    sentences: list[list[int]] = []
    for chunk in chunks:
        cps = [ord(ch) for ch in chunk if ch == " " or ch in valid_tokens]
        if cps:
            sentences.append(cps)
    return sentences
