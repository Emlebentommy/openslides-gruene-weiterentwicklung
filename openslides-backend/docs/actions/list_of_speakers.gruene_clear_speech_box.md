## Payload
```js
{ id: Id; }
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): removes all entries from the speech
box of the list of speakers
([gruene_speech_box_entry.delete](gruene_speech_box_entry.delete.md)). With
quoted speech boxes, the next draw begins again with the box for women
(`list_of_speakers/gruene_speech_box_women_next` becomes true).

## Permissions
The request user needs `list_of_speakers.can_manage`.
