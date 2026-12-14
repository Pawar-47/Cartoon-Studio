import array
import wave
from pathlib import Path

import pytest

from app.audio import (
    DEFAULT_URDU_VOICE,
    SpeechGenerationError,
    generate_episode_audio,
)


class FakeSynthesizer:
    def synthesize(self, text, voice_id, output_path):
        output_path.parent.mkdir(parents=True, exist_ok=True)
        samples = array.array("h", [1200, -1200] * 2205)
        with wave.open(str(output_path), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(22050)
            output.writeframes(samples.tobytes())


def test_generates_scene_timed_urdu_dialogue_clips_and_episode_mix(tmp_path):
    plan = {
        "language": "ur",
        "characters": [
            {"id": "ali", "voice_profile": DEFAULT_URDU_VOICE},
            {"id": "bilu", "voice_profile": "ur_PK-aegis_female-medium"},
        ],
        "scenes": [
            {
                "id": "market",
                "duration_seconds": 30,
                "dialogue": [
                    {
                        "character_id": "ali",
                        "text": "السلام علیکم!",
                        "start_seconds": 2,
                        "duration_seconds": 2,
                    }
                ],
            },
            {
                "id": "street",
                "duration_seconds": 30,
                "dialogue": [
                    {
                        "character_id": "bilu",
                        "text": "وعلیکم السلام!",
                        "start_seconds": 3,
                        "duration_seconds": 2,
                    }
                ],
            },
        ],
    }
    result = generate_episode_audio(
        plan,
        tmp_path / "audio",
        tmp_path / "data",
        synthesizer=FakeSynthesizer(),
    )
    assert result["dialogue_line_count"] == 2
    assert result["voices"] == [
        "ur_PK-aegis_female-medium",
        "ur_PK-fasih-medium",
    ]
    assert result["duration_seconds"] == 60
    assert len(result["clips"]) == 2
    assert result["clips"][0]["timeline_start_seconds"] == 2
    assert result["clips"][1]["timeline_start_seconds"] == 33
    with wave.open(result["audio_path"], "rb") as mixed:
        assert mixed.getframerate() == 22050
        assert mixed.getnframes() == 60 * 22050
        assert mixed.getnchannels() == 1
    subtitles = Path(result["subtitles_path"]).read_text(encoding="utf-8")
    assert "00:00:02,000 --> 00:00:02,200" in subtitles
    assert "السلام علیکم!" in subtitles
    assert "00:00:33,000 --> 00:00:33,200" in subtitles


def test_rejects_non_urdu_episode_before_loading_speech_runtime(tmp_path):
    with pytest.raises(SpeechGenerationError, match="Pakistani Urdu"):
        generate_episode_audio(
            {"language": "en", "scenes": [], "characters": []},
            tmp_path / "audio",
            tmp_path / "data",
            synthesizer=FakeSynthesizer(),
        )


def test_rejects_unknown_character_voice_profile(tmp_path):
    plan = {
        "language": "ur",
        "characters": [{"id": "ali", "voice_profile": "unknown-voice"}],
        "scenes": [
            {
                "id": "scene-1",
                "duration_seconds": 30,
                "dialogue": [
                    {
                        "character_id": "ali",
                        "text": "یہ ایک ٹیسٹ ہے۔",
                        "start_seconds": 1,
                        "duration_seconds": 2,
                    }
                ],
            }
        ],
    }
    with pytest.raises(SpeechGenerationError, match="unsupported voice profile"):
        generate_episode_audio(
            plan,
            tmp_path / "audio",
            tmp_path / "data",
            synthesizer=FakeSynthesizer(),
        )

@pytest.mark.parametrize("start_seconds", [1.0, 0.9])
def test_rejects_dialogue_that_runs_past_its_scene_boundary(tmp_path, start_seconds):
    plan = {
        "language": "ur",
        "characters": [{"id": "ali", "voice_profile": DEFAULT_URDU_VOICE}],
        "scenes": [
            {
                "id": "short-scene",
                "duration_seconds": 1,
                "dialogue": [
                    {
                        "character_id": "ali",
                        "text": "یہ ایک ٹیسٹ ہے۔",
                        "start_seconds": start_seconds,
                        "duration_seconds": 0.1,
                    }
                ],
            }
        ],
    }
    with pytest.raises(SpeechGenerationError, match="outside its duration|scene boundary"):
        generate_episode_audio(
            plan,
            tmp_path / "audio",
            tmp_path / "data",
            synthesizer=FakeSynthesizer(),
        )


def _subtitle_plan(subtitle_mode, subtitle_text="", text="السلام علیکم!"):
    return {
        "language": "ur",
        "subtitle_mode": subtitle_mode,
        "characters": [{"id": "ali", "voice_profile": DEFAULT_URDU_VOICE}],
        "scenes": [
            {
                "id": "market",
                "duration_seconds": 30,
                "dialogue": [
                    {
                        "character_id": "ali",
                        "text": text,
                        "subtitle_text": subtitle_text,
                        "start_seconds": 2,
                        "duration_seconds": 2,
                    }
                ],
            }
        ],
    }


def test_subtitle_mode_urdu_writes_the_dialogue_text(tmp_path):
    result = generate_episode_audio(
        _subtitle_plan("urdu"),
        tmp_path / "audio",
        tmp_path / "data",
        synthesizer=FakeSynthesizer(),
    )
    assert result["subtitle_mode"] == "urdu"
    assert result["subtitle_entry_count"] == 1
    assert "السلام علیکم!" in Path(result["subtitles_path"]).read_text(encoding="utf-8")


def test_subtitle_mode_roman_urdu_writes_the_planned_subtitle_text(tmp_path):
    result = generate_episode_audio(
        _subtitle_plan("roman_urdu", subtitle_text="Assalam-o-Alaikum!"),
        tmp_path / "audio",
        tmp_path / "data",
        synthesizer=FakeSynthesizer(),
    )
    assert result["subtitle_mode"] == "roman_urdu"
    assert result["subtitle_entry_count"] == 1
    subtitles = Path(result["subtitles_path"]).read_text(encoding="utf-8")
    assert "Assalam-o-Alaikum!" in subtitles
    assert "السلام علیکم!" not in subtitles


def test_subtitle_mode_none_writes_no_entries(tmp_path):
    result = generate_episode_audio(
        _subtitle_plan("none"),
        tmp_path / "audio",
        tmp_path / "data",
        synthesizer=FakeSynthesizer(),
    )
    assert result["subtitle_mode"] == "none"
    assert result["subtitle_entry_count"] == 0
    # The file still exists so the render step keeps a stable input list.
    assert Path(result["subtitles_path"]).read_text(encoding="utf-8") == ""


def test_roman_urdu_rejects_a_line_without_subtitle_text(tmp_path):
    with pytest.raises(SpeechGenerationError, match="no subtitle_text"):
        generate_episode_audio(
            _subtitle_plan("roman_urdu"),
            tmp_path / "audio",
            tmp_path / "data",
            synthesizer=FakeSynthesizer(),
        )


def test_rejects_unknown_subtitle_mode(tmp_path):
    with pytest.raises(SpeechGenerationError, match="Unsupported subtitle_mode"):
        generate_episode_audio(
            _subtitle_plan("klingon"),
            tmp_path / "audio",
            tmp_path / "data",
            synthesizer=FakeSynthesizer(),
        )


def test_generated_audio_includes_manual_correction_viseme_seed(tmp_path):
    result = generate_episode_audio(
        _subtitle_plan("urdu", text="بابا بازار گیا"),
        tmp_path / "audio",
        tmp_path / "data",
        synthesizer=FakeSynthesizer(),
    )
    clip = result["clips"][0]
    assert clip["viseme_track"]
    assert {"time", "viseme", "openness"} == set(clip["viseme_track"][0])
    assert all(
        point["viseme"] in {
            "rest", "aa", "ou", "ee", "ih", "bilabial",
            "labiodental", "dental",
        }
        for point in clip["viseme_track"]
    )


def _recorded_wav(path, duration_seconds=0.1):
    samples = array.array("h", [900, -900] * int(22050 * duration_seconds / 2))
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(22050)
        output.writeframes(samples.tobytes())
    return path


class _UnavailableSynthesizer:
    def synthesize(self, text, voice_id, output_path):
        raise AssertionError("A recorded line must not call the speech engine")


def test_recorded_line_replaces_the_speech_engine(tmp_path):
    recording = _recorded_wav(tmp_path / "recorded.wav")
    result = generate_episode_audio(
        _subtitle_plan("urdu"),
        tmp_path / "audio",
        tmp_path / "data",
        synthesizer=_UnavailableSynthesizer(),
        recordings={("market", 1): recording},
    )
    assert result["recorded_line_count"] == 1
    assert result["tts_line_count"] == 0
    assert result["clips"][0]["source"] == "recorded"
    assert Path(result["audio_path"]).is_file()


def test_missing_recorded_file_is_reported(tmp_path):
    with pytest.raises(SpeechGenerationError, match="recorded line"):
        generate_episode_audio(
            _subtitle_plan("urdu"),
            tmp_path / "audio",
            tmp_path / "data",
            synthesizer=_UnavailableSynthesizer(),
            recordings={("market", 1): tmp_path / "not-there.wav"},
        )


def test_recorded_audio_must_match_the_mix_contract(tmp_path):
    from app.audio import validate_recorded_audio

    assert validate_recorded_audio(_recorded_wav(tmp_path / "ok.wav").read_bytes()) > 0
    with wave.open(str(tmp_path / "stereo.wav"), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(44100)
        output.writeframes(b"\x00\x00" * 100)
    with pytest.raises(SpeechGenerationError, match="mono 16-bit PCM"):
        validate_recorded_audio((tmp_path / "stereo.wav").read_bytes())
    with pytest.raises(SpeechGenerationError, match="readable WAV"):
        validate_recorded_audio(b"not a wav file")
