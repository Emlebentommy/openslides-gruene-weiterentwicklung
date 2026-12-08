## Payload
```js
{
// Required
    list_of_speakers_id: Id;
    meeting_user_id: Id;

// Optional
    box: "open" | "women";  // default "open"
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): puts a participant into the speech box
of a list of speakers. With `meeting/gruene_speech_box_enabled`, participants
cannot put themselves on the list of speakers with a normal speech
([speaker.create](speaker.create.md)). They go into the speech box instead,
and those who manage the list of speakers draw from it
([list_of_speakers.gruene_draw_speech_box](list_of_speakers.gruene_draw_speech_box.md)).
`created` is set to the current time.

The action fails if
- `meeting/gruene_speech_box_enabled` is false,
- `box` is `women` and `meeting/gruene_speech_box_quoted` is false, or the
  gender of the participant is not `female`,
- the list of speakers is closed and the request user does not have
  `list_of_speakers.can_manage`,
- `meeting/list_of_speakers_present_users_only` is true and the participant
  is not present,
- the participant is already in a box of this list of speakers,
- the participant waits on the list of speakers with a normal speech and
  `meeting/list_of_speakers_allow_multiple_speakers` is false.

Points of order, interposed questions and interventions do not go through the
speech box.

## Permissions
The request user needs `list_of_speakers.can_be_speaker` to put themselves
in, otherwise `list_of_speakers.can_manage`. If the request user is a
delegator and `meeting/users_forbid_delegator_in_list_of_speakers` is true,
they need `list_of_speakers.can_manage` for themselves as well.

## Restriction
Entries can be seen by users with `list_of_speakers.can_see`, own entries also
with `list_of_speakers.can_be_speaker`. So everybody who sees the list of
speakers sees how many participants are in each box. `meeting_user_id` and
`created` (restriction mode B) can only be seen by users with
`list_of_speakers.can_manage` and by the participant of the entry.
