## Payload
```js
{
    id: Id;
    count: number;  // 1 to 1000
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): draws up to `count` participants at
random from the speech box of the list of speakers
([gruene_speech_box_entry.create](gruene_speech_box_entry.create.md)). The
randomness comes from the operating system (`secrets.SystemRandom`).

The drawn participants go to the end of the list of speakers in the order of
the draw, each with a normal speech ([speaker.create](speaker.create.md)), and
leave the speech box. The others stay in the box.

With `meeting/gruene_speech_box_quoted`, there is an open box and a box for
women. The draw alternates between the boxes, also from one draw to the next:
`list_of_speakers/gruene_speech_box_women_next` tells whether the box for
women is next. It is true at the beginning and after
[list_of_speakers.gruene_clear_speech_box](list_of_speakers.gruene_clear_speech_box.md).
If the box whose turn it is is empty, the draw takes the other one. Without
quoting, all entries form one box.

Participants who cannot be on the list of speakers now are not drawn and stay
in the box: those who are absent while
`meeting/list_of_speakers_present_users_only` is true, and those who wait on
the list with a normal speech while
`meeting/list_of_speakers_allow_multiple_speakers` is false.

The action fails if the box is empty or if nobody in it can be drawn.

The result contains `drawn_meeting_user_ids` in the order of the draw.

## Permissions
The request user needs `list_of_speakers.can_manage`.
