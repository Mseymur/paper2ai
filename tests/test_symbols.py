"""Symbols the PDF cannot name: filled in where the AI saw them, never lost, never turned into a digit."""
import pytest

from paper2ai import symbols


@pytest.mark.parametrize(("printed", "seen", "result"), [
    ("the effect was r = \ufffd0.47, p < .01 overall", "the effect was r = 0.47, p < .01 overall", "the effect was r = \ufffd0.47, p < .01 overall"),
    ("the value was 0.19 \ufffd 0.07 for all", "the value was 0.19 ± 1 0.07 for all", "the value was 0.19 \ufffd 0.07 for all"),
    ("the value was 0.19 \ufffd 0.07 for all", "the value was 0.19 ± 0.07 for all", "the value was 0.19 ± 0.07 for all"),
    ("the effect was r =\ufffd0.47 for all", "the effect was r = 0.47 for all", "the effect was r =\ufffd0.47 for all"),
    ("the value 0.47\ufffd was high", "the value 0.47 was high", "the value 0.47\ufffd was high"),
    ("the value 0.47\ufffd was high", "the value 0.471 was high", "the value 0.47\ufffd was high"),
    ("we found p = 0.05 \ufffd in all", "we found p ≠ 0.05 ± in all", "we found p = 0.05 ± in all"),
    ("a level of 10<sup>\ufffd3</sup> was used", "a level of 10^-3 was used", "a level of 10<sup>-3</sup> was used"),
    ("we found (\ufffd<sup>2</sup> = 4.22) here", "we found (χ² = 4.22) here", "we found (χ<sup>2</sup> = 4.22) here"),
    ("a large reduced \ufffd <sup>2</sup> \ufffd 27", "a large reduced χ² = 27", "a large reduced χ<sup>2</sup> = 27"),
    ("the parts \ufffd<sub>1</sub> and \ufffd<sub>2</sub>", "the parts ε₁ and ε₂", "the parts ε<sub>1</sub> and ε<sub>2</sub>"),
    ("for all k<sub>\ufffd</sub> \ufffd 10 we saw", "for all $k_\\perp \\ge 10$ we saw", "for all k<sub>⊥</sub> ≥ 10 we saw"),
    ("the value of \ufffd was small", "the value of $\\hslash$ was small", "the value of \ufffd was small"),
    ("the value \ufffd was measured", "the value ²³ was measured", "the value \ufffd was measured"),
    ("a rate (\ufffd<sub>H2</sub> = 275) here", "a rate (ν_{H₂} = 275) here", "a rate (ν<sub>H2</sub> = 275) here"),
    ("a rate (\ufffd<sub>H2</sub> = 275) here", "a rate (νH2 = 275) here", "a rate (ν<sub>H2</sub> = 275) here"),
    ("\ufffd\ufffdThere are 3 types", "There are 3 types", "- There are 3 types"),
    ("\ufffd 0.47 is the mean", "0.47 is the mean", "\ufffd 0.47 is the mean"),
    ("by Jesus \ufffd Omar Alvarez \ufffd and Buttner, \ufffd O. et al.", "by Jesús Omar Álvarez and Büttner, O. et al.",
     "by Jesús Omar Álvarez and Büttner, O. et al."),
    ("by Florack, A., & G oritz, \ufffd A. S.", "by Florack, A., & Göritz, A. S.", "by Florack, A., & Göritz, A. S."),
    ("to resume it was \ufffd 0.47 again", "to résumé it was 0.47 again", "to resume it was \ufffd 0.47 again"),
    ("the file\ufffd\ufffdname<sup>2</sup> was read", "the file_name^2 was read", "the file\ufffd\ufffdname<sup>2</sup> was read"),
    ("application of AFTA<sup>\ufffd</sup>. In: Meeting", "application of AFTA®. In: Meeting", "application of AFTA<sup>®</sup>. In: Meeting"),
    ("a rate of 84 ml min<sup>\ufffd1</sup> ), and", "a rate of 84 ml min⁻¹), and", "a rate of 84 ml min<sup>−1</sup> ), and"),
    ("transfer to RE<sup>3</sup>\ufffd in a host", "transfer to RE³⁺ in a host", "transfer to RE<sup>3+</sup> in a host"),
    ("video. The \ufffd <sub>\ufffd</sub> denotes the label", "video. The yk denotes the label", "video. The y<sub>k</sub> denotes the label"),
    ("a level of 10<sup>\ufffd</sup> was used", "a level of 10⁵ was used", "a level of 10<sup>5</sup> was used"),
    ("genotoxic e\ufffdects in \ufffduorescence", "genotoxic effects in fluorescence", "genotoxic effects in fluorescence")])
def test_an_unknown_symbol_never_vanishes_or_becomes_a_digit(printed, seen, result):
    assert symbols.fill_unknown(printed, seen) == result


@pytest.mark.parametrize(("exact", "seen", "right"), [
    # the AI also copied the end of the line above: its full stop is no symbol of ours
    ("\ufffd Second, by letting users compare products", "a more fun offering. Second, by letting users compare products",
     "- Second, by letting users compare products"),
    ("\ufffdp < 0.05, \ufffd\ufffdp < 0.01 (corrected)", "for all of the groups. *p < 0.05, **p < 0.01 (corrected)",
     "*p < 0.05, **p < 0.01 (corrected)"),
    ("scale 1\u20137, 1 \ufffd Headset, 7 \ufffd Phone", "easier to read (see notes). scale 1\u20137, 1 = Headset, 7 = Phone and more of it",
     "scale 1\u20137, 1 = Headset, 7 = Phone"),
    ("V\ufffdalkkynen, P., Boyer, A. (2011)", "10.1007/s10055 V\u00e4lkkynen, P., Boyer, A. (2011) [cut off below]",
     "V\u00e4lkkynen, P., Boyer, A. (2011)"),
    # one nameless letter can stand for two or three
    ("\ufffde kit has enough bu\ufffders", "The kit has enough buffers", "The kit has enough buffers"),
    ("\ufffde kit has enough bu\ufffders", "from the last line. The kit has enough buffers and the next", "The kit has enough buffers"),
    ("and probably a lot more \ufffd\ufffd", "and probably a lot more NWJ", "and probably a lot more NWJ"),
    # nothing of the neighbours may slip in where the AI saw nothing
    ("This proves the theorem. \ufffd", "This proves the theorem. Next line begins here", "This proves the theorem. \ufffd"),
    ("This proves the theorem. \ufffd", "end of the last line. This proves the theorem. \u220e", "This proves the theorem. \u220e"),
])
def test_what_the_ai_copied_from_neighbouring_lines_does_not_count(exact, seen, right):
    assert symbols.fill_unknown(exact, seen) == right
