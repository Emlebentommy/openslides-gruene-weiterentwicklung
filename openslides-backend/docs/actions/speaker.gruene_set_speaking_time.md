## Payload
```js
{
    id: Id;
    gruene_speaking_time: number | null; // seconds, at least 1
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): sets or removes the individual speaking
time of a speaker.

When the speaker is called ([speaker.speak](speaker.speak.md)) and
`meeting/list_of_speakers_couple_countdown` is true, the countdown given by
`meeting/list_of_speakers_countdown_id` starts with `gruene_speaking_time`
instead of its `default_time`. This also applies to interventions and
interposed questions. The `default_time` of the countdown stays unchanged, so
the following speakers get the regular time again. Only if the regular time
is 0 (a stopwatch), `default_time` becomes the individual time for this
speech, so that clients show a countdown.

If the coupled countdown currently belongs to the speaker, it is adjusted at
once. It belongs to the speaker who is speaking, or, while nobody speaks, to
the speaker who was interrupted last. The remaining time is
`gruene_speaking_time` minus the time already spoken (pauses excluded). If
`null` is given, the time the speaker would get without it is used instead:
the intervention time, 0 for interposed questions, otherwise the regular
time. A running countdown keeps running, a stopped one stays stopped.

While another speaker of the same list speaks (interposed question), the
countdown is left alone. When the speaker continues
([speaker.unpause](speaker.unpause.md)), the countdown runs with the remaining
time, computed the same way. This is part of the GRUENE fix for the list of
speakers countdown, see
`openslides_backend/action/actions/speaker/gruene_los_countdown.py`.

## Permission
The request user needs `list_of_speakers.gruene_can_manage_speaking_time`.
`list_of_speakers.can_manage` includes it.
