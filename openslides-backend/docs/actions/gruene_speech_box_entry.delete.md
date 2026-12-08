## Payload
```js
{ id: Id; }
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): takes a participant out of the speech
box of a list of speakers.

A participant also leaves the speech box of a list of speakers when they get
on this list with a normal speech, be it by a draw or directly by those who
manage the list of speakers ([speaker.create](speaker.create.md)).

## Permissions
Participants can take themselves out. Otherwise the request user needs
`list_of_speakers.can_manage`.
