package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
	"github.com/OpenSlides/openslides-go/perm"
)

// TestAssignmentCandidateModeBGruene tests the restriction of
// assignment_candidate/gruene_application_private (fork of Bündnis 90/Die
// Grünen, Wunsch 1). The request user 1 is meeting user 10.
func TestAssignmentCandidateModeBGruene(t *testing.T) {
	f := collection.AssignmentCandidate{}.Modes("B")

	testCase(
		"own application without permissions",
		t,
		f,
		false,
		`---
		assignment_candidate/1:
			assignment_id: 7
			meeting_user_id: 10
		assignment/7/meeting_id: 30
		meeting_user/10/user_id: 1
		`,
	)

	testCase(
		"own application",
		t,
		f,
		true,
		`---
		assignment_candidate/1:
			assignment_id: 7
			meeting_user_id: 10
		assignment/7/meeting_id: 30
		meeting_user/10/user_id: 1
		`,
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"application of someone else",
		t,
		f,
		false,
		`---
		assignment_candidate/1:
			assignment_id: 7
			meeting_user_id: 20
		assignment/7/meeting_id: 30
		meeting_user/20/user_id: 2
		`,
		withPerms(30, perm.AssignmentCanSee, perm.AssignmentCanNominateOther),
	)

	testCase(
		"candidate without meeting user",
		t,
		f,
		false,
		`---
		assignment_candidate/1/assignment_id: 7
		assignment/7/meeting_id: 30
		`,
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"assignment.can_manage",
		t,
		f,
		true,
		`---
		assignment_candidate/1:
			assignment_id: 7
			meeting_user_id: 20
		assignment/7/meeting_id: 30
		meeting_user/20/user_id: 2
		`,
		withPerms(30, perm.AssignmentCanSee, perm.AssignmentCanManage),
	)

	testCase(
		"anonymous",
		t,
		f,
		false,
		`---
		organization/1/enable_anonymous: true
		assignment_candidate/1:
			assignment_id: 7
			meeting_user_id: 20
		assignment/7/meeting_id: 30
		meeting_user/20/user_id: 2
		meeting/30:
			enable_anonymous: true
			anonymous_group_id: 1337
		`,
		withPerms(30, perm.AssignmentCanSee),
		withRequestUser(0),
	)

	testCase(
		"anonymous can see the public part",
		t,
		collection.AssignmentCandidate{}.Modes("A"),
		true,
		`---
		organization/1/enable_anonymous: true
		assignment_candidate/1:
			assignment_id: 7
			meeting_user_id: 20
		assignment/7/meeting_id: 30
		meeting_user/20/user_id: 2
		meeting/30:
			enable_anonymous: true
			anonymous_group_id: 1337
		`,
		withPerms(30, perm.AssignmentCanSee),
		withRequestUser(0),
	)
}

// TestMeetingMediafileApplicationFileGruene tests who can see the files of an
// application (Wunsch 1). The files are in a folder only for the admin group
// 2. The request user 1 is meeting user 10 in group 1337 (withPerms) and can
// see the meeting.
func TestMeetingMediafileApplicationFileGruene(t *testing.T) {
	f := collection.MeetingMediafile{}.Modes("A")

	data := func(field string, fields string, candidateUser string) string {
		return `---
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
			inherited_access_group_ids: [2]
			gruene_application_candidate_id: 5
			gruene_application_field: ` + field + `
		assignment_candidate/5:
			assignment_id: 7
			meeting_user_id: 20
		assignment/7/meeting_id: 30
		meeting_user/20/user_id: ` + candidateUser + `
		meeting/30:
			committee_id: 404
			group_ids: [2, 1337]
			admin_group_id: 2
			gruene_application_fields: ` + fields + `
		group/2/id: 2
		group/1337/meeting_user_ids: [10]
		meeting_user/10/user_id: 1
		`
	}

	const defaults = "null"
	const privateImage = `[{"key": "text", "label": "Text", "type": "markup"}, {"key": "image", "label": "Bild", "type": "image", "private": true}]`
	const publicImage = `[{"key": "image", "label": "Bild", "type": "image", "private": false}]`

	testCase(
		"public field with assignment.can_see",
		t,
		f,
		true,
		data("image", publicImage, "2"),
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"default fields with assignment.can_see",
		t,
		f,
		true,
		data("pdf", defaults, "2"),
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"public field without assignment.can_see",
		t,
		f,
		false,
		data("image", publicImage, "2"),
		withPerms(30, perm.MediafileCanSee),
	)

	testCase(
		"private field of someone else",
		t,
		f,
		false,
		data("image", privateImage, "2"),
		withPerms(30, perm.AssignmentCanSee, perm.MediafileCanSee),
	)

	testCase(
		"private field of the own application",
		t,
		f,
		true,
		data("image", privateImage, "1"),
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"private field with assignment.can_manage",
		t,
		f,
		true,
		data("image", privateImage, "2"),
		withPerms(30, perm.AssignmentCanSee, perm.AssignmentCanManage),
	)

	testCase(
		"field that is not configured any more",
		t,
		f,
		false,
		data("pdf", publicImage, "2"),
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"field that is not configured any more, own application",
		t,
		f,
		true,
		data("pdf", publicImage, "1"),
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"no application file",
		t,
		f,
		false,
		`---
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
			inherited_access_group_ids: [2]
		meeting/30:
			committee_id: 404
			group_ids: [2, 1337]
		group/2/id: 2
		group/1337/meeting_user_ids: [10]
		meeting_user/10/user_id: 1
		`,
		withPerms(30, perm.AssignmentCanSee, perm.AssignmentCanManage, perm.MediafileCanSee),
	)

	testCase(
		"mediafile of an application file",
		t,
		collection.Mediafile{}.Modes("A"),
		true,
		`---
		mediafile/1:
			owner_id: meeting/30
			meeting_mediafile_ids: [1]
		meeting_mediafile/1:
			meeting_id: 30
			mediafile_id: 1
			is_public: false
			inherited_access_group_ids: [2]
			gruene_application_candidate_id: 5
			gruene_application_field: image
		assignment_candidate/5:
			assignment_id: 7
			meeting_user_id: 20
		assignment/7/meeting_id: 30
		meeting_user/20/user_id: 2
		meeting/30:
			committee_id: 404
			group_ids: [2, 1337]
		group/2/id: 2
		group/1337/meeting_user_ids: [10]
		meeting_user/10/user_id: 1
		`,
		withPerms(30, perm.AssignmentCanSee),
	)
}
