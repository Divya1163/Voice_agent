# SOP v3.0: Pause-Aware Turn Detection for Voice Interviews

Portfolio project · Python, ElevenLabs, LLM API · Supersedes v2.0 · 26 December 2026

## 1. Problem and goal

Voice agents often cut people off when they pause to think. This project measures that problem in interview answers from Indian English and Hinglish speakers, then tries to reduce it without making replies feel slow.

**Research question:** can combining silence length with what has been said so far reduce false cut-offs compared with a fixed silence timeout, at a similar response delay?

The voice interview coach is the test bed. Turn detection is the main contribution.

## 2. Existing work

This problem is actively worked on, so the project does not claim to be first. It compares against existing tools and tests them on its own speech setting.

| Tool | Approach |
| --- | --- |
| [Pipecat Smart Turn](https://github.com/pipecat-ai/smart-turn) | Open audio-based model |
| [LiveKit turn detector](https://huggingface.co/livekit/turn-detector) | Model that reads the transcript; includes Hindi. Check its licence before use |
| [Indic turn detector](https://huggingface.co/tarun7r/indic-turn-detector) | Community text model covering Hinglish and Indic languages |

## 3. Scope

| Release | In scope |
| --- | --- |
| v1: Voice MVP | Push-to-talk, speech-to-text, LLM, text-to-speech, in-session memory, error handling |
| v2: Benchmark | Pause dataset, replay tool, fixed-timeout and existing-model baselines |
| v3: Pause-aware agent | Own method, hands-free interview coach, results report |

Out of scope: interruption while the assistant speaks, scoring reports, user accounts, public hosting and training a large model. The coach asks 5 questions with follow-ups.

## 4. Architecture

Live pipeline: microphone → voice activity detection → turn detector → speech-to-text → LLM → text-to-speech → playback.

- Every turn detector shares one interface: audio and transcript so far in, wait or respond out.
- A maximum silence limit always ends the turn, so the agent never waits forever.
- Text-based detectors need a transcript at each pause. Test streaming transcription against sending each segment, and count the added delay.
- The replay tool feeds recorded audio through the same detector code, using only what was heard up to that moment.
- Each provider sits behind its own module so it can be mocked.
- The microphone is local; use headphones to avoid echo.

## 5. Dataset

- Aim for 8–10 speakers and at least 150 pauses, as answers to mock interview questions.
- Label each pause as *still speaking* or *finished*, and mark when it starts and ends.
- Split by speaker: tune on one group and keep the other untouched for the final test.
- Get written consent that states the purpose, who processes the audio, how long it is kept and how to withdraw.
- Do not publish recordings without separate permission. Publish only summary results by default.

## 6. Methods to compare

1. Fixed silence timeouts of 0.5, 0.8, 1.5 and 2.5 seconds.
2. One or two existing models from section 2.
3. Own method, version A: rules that wait longer after fillers, conjunctions or unfinished phrases.
4. Own method, version B: a small classifier using pause length, transcript features and question type.

## 7. Evaluation

| Metric | Definition |
| --- | --- |
| False cut-off rate | Share of *still speaking* pauses where the agent decides to respond |
| Response delay | Time from true end of answer to the respond decision: median and slowest 5% |
| Time to first audio | True end of answer to start of playback |
| Word error rate | Against reference transcripts |

Plot false cut-off rate against response delay for every method. Report speaker-level variation and the number of pauses, because a small sample limits what the results prove.

## 8. Development plan

Durations assume 2–3 focused hours per working day and are estimates.

| Phase | Work | Days | Exit criterion |
| --- | --- | --- | --- |
| 1 | Voice MVP, tests and GitHub Actions, release v1 | 18–26 | A spoken follow-up conversation works |
| 2 | Consent, recording and labelling | 4–5 | Labelled, speaker-split dataset |
| 3 | Replay tool and baselines, release v2 | 4–5 | One command reproduces baseline results |
| 4 | Own method, versions A and B | 6–8 | Both compared on tuning speakers |
| 5 | Live hands-free coach | 4–5 | A 5-question session works |
| 6 | Final test, report and demo, release v3 | 3–4 | Portfolio checklist complete |

Total: about 39–53 working days. If time is short, skip version B before cutting evaluation.

## 9. Testing, limits and privacy

- Automated tests use mocked APIs and cover silence, long pauses, noise, timeouts, empty transcripts and replay repeatability.
- Keep timeouts, maximum answer length and a monthly spending cap in a config file.
- Keys stay in `.env`. Recordings, transcripts and personal details stay out of the repository and logs.
- Delete recordings on the date promised in the consent form, and check each provider’s retention terms.

## 10. Learning record

- `DECISIONS.md`: options, choice and reason.
- `LEARNING_LOG.md`: experiments, failures and what changed next.
- `RESULTS.md`: every method tried, including those that did not help.

## 11. Definition of done

- [ ] A hands-free mock interview runs from start to finish.
- [ ] Baselines and own method are compared on speakers not used for tuning.
- [ ] README explains the problem, architecture, results and limitations.
- [ ] A demo video shows the same paused answer under a fixed timeout and the chosen method.
- [ ] Another person can reproduce the run with shareable sample audio.
- [ ] The resume line uses only measured results.

A result where your method does not beat an existing model is still worth publishing, with the reason why.
