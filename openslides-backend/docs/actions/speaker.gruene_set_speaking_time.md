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
instead of its `default_time`. The `default_time` of the countdown stays
unchanged, so the following speakers get the regular time again.

If the speaker is currently speaking (`begin_time != None && end_time == None`),
the coupled countdown is adjusted at once: the remaining time is
`gruene_speaking_time` (or the countdown's `default_time` if `null` is given)
minus the time already spoken (pauses excluded). A running countdown keeps
running, a stopped one stays stopped. While another speaker of the same list
speaks (interposed question), the countdown is left alone.

When a speaker with an individual time continues after a pause or an
interposed question ([speaker.unpause](speaker.unpause.md)), the coupled
countdown runs with the remaining time, computed the same way. Without an
individual time, `speaker.unpause` behaves as before.

## Permission
The request user needs `list_of_speakers.can_manage`.
