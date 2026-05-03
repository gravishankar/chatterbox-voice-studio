# Voice Profiles

Voice profiles define how Chatterbox generates audio.
They are simple YAML files — easy to create, share, and version.

## Structure

```
voices/
  examples/          Built-in profiles ready to use
    narrator.yaml    Neutral, clear, professional
    guide.yaml       Warm, encouraging, learner-friendly
    pip.yaml         Sparkitos character voice
    reference/       Drop your reference WAV files here
  community/         Profiles shared by the community (PRs welcome)
```

## Create your own profile

Copy any example YAML, edit the fields, and point `reference_audio`
at your own WAV file. That's all.

```yaml
profile_id: my_voice_v1
description: "My custom voice"

chatterbox:
  emotion_exaggeration: 0.5  # 0.3 (calm) → 0.8 (expressive)
  cfg_weight: 0.5
  sample_rate: 24000

reference_audio: voices/examples/reference/my_sample.wav
```

## Share your voice profile

PRs to `voices/community/` are welcome.
Do not include reference audio files of other people without their consent.
