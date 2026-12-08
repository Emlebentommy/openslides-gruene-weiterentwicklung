## GRUENE: Payload (Wunsch 1)
Fork of Bündnis 90/Die Grünen.
```js
{
// required
    assignment_id: Id;
    application: { [key: string]: string };   // texts of the text and markup fields
// optional
    meeting_user_id: Id;                       // default: the request user
    files: { [key: string]: { filename: string; file: string } | null };  // file: base64
}
```

## Action
Saves the application of a person in an election. If the person is no
candidate of the assignment yet, the action creates the candidate (like
`assignment_candidate.create`). Returns the id of the candidate.

- Only possible if `meeting/gruene_applications_enabled` is set and the phase
  of the assignment is not `finished`.
- The fields are `meeting/gruene_application_fields` or, if it is empty, the
  default fields (application text, picture, political CV, endorsement,
  transparency declaration, application as PDF).
- `application` contains the texts of all text fields. Missing keys are empty.
  Markup is cleaned like other HTML fields. Unknown keys and keys of file
  fields are an error.
- `files`: a new file replaces the file of the field, `null` removes it. Files
  of fields that are not given stay. Images: JPG, PNG, GIF or WebP, at most
  10 MB; PDF: at most 20 MB.
- Required fields must not be empty afterwards.
- Texts of public fields go to `gruene_application`, texts of private fields
  to `gruene_application_private`. `gruene_application_submitted_at` is set on
  the first save, `gruene_application_updated_at` on every save.
- Files are uploaded as mediafiles into the folder `Bewerbungen/<title of the
  assignment>` (`Applications/…` in English meetings), with the admin group as
  access group, and linked to the application with
  `meeting_mediafile/gruene_application_candidate_id` and
  `meeting_mediafile/gruene_application_field`. Replaced and removed files are
  deleted.
- On the first save it sends an email to the members of the admin group and
  of all groups with the permission
  `assignment.gruene_can_receive_notifications`, if
  `meeting/gruene_notify_admins_new_application` is set (like the emails about
  new motions of `motion.create`).

`assignment_candidate.delete` also deletes the files of the application.

## Permissions
For the own application (no `meeting_user_id` or the one of the request user):
`assignment.can_nominate_self`, and the phase must be `search` unless the user
has `assignment.can_manage`. For the application of another person:
`assignment.can_manage`.

## Visibility
The autoupdate service shows `gruene_application_private` and the files of
private fields only to users with `assignment.can_manage` and the candidate
themselves. The files of public fields can be seen by everyone who can see the
candidate.
