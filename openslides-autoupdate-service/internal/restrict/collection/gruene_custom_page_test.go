package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
	"github.com/OpenSlides/openslides-go/perm"
)

// TestGrueneCustomPageModeA tests the restriction of custom pages (fork of
// Bündnis 90/Die Grünen, Wunsch 5). withPerms makes the request user meeting
// user 10 in group 1337 of meeting 30.
func TestGrueneCustomPageModeA(t *testing.T) {
	f := collection.GrueneCustomPage{}.Modes("A")

	testCase(
		"not in the meeting",
		t,
		f,
		false,
		`---
		gruene_custom_page/1:
			meeting_id: 30
			published: true
		meeting/30/committee_id: 300
		`,
	)

	testCase(
		"published for everybody",
		t,
		f,
		true,
		`---
		gruene_custom_page/1:
			meeting_id: 30
			published: true
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"not published",
		t,
		f,
		false,
		`---
		gruene_custom_page/1:
			meeting_id: 30
			published: false
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"not published, can manage pages",
		t,
		f,
		true,
		`---
		gruene_custom_page/1:
			meeting_id: 30
			published: false
			group_ids: [7]
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30, perm.GrueneCustomPageCanManage),
	)

	testCase(
		"published for the own group",
		t,
		f,
		true,
		`---
		gruene_custom_page/1:
			meeting_id: 30
			published: true
			group_ids: [7, 1337]
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"published for another group",
		t,
		f,
		false,
		`---
		gruene_custom_page/1:
			meeting_id: 30
			published: true
			group_ids: [7]
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30, perm.MediafileCanManage),
	)

	testCase(
		"locked out",
		t,
		f,
		false,
		`---
		gruene_custom_page/1:
			meeting_id: 30
			published: true
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		meeting_user/10/locked_out: true
		`,
		withPerms(30, perm.GrueneCustomPageCanManage),
	)

	testCase(
		"anonymous, published for everybody",
		t,
		f,
		true,
		`---
		organization/1/enable_anonymous: true
		gruene_custom_page/1:
			meeting_id: 30
			published: true
		meeting/30:
			enable_anonymous: true
			anonymous_group_id: 1337
		`,
		withPerms(30),
		withRequestUser(0),
	)

	testCase(
		"anonymous, published for the public group",
		t,
		f,
		true,
		`---
		organization/1/enable_anonymous: true
		gruene_custom_page/1:
			meeting_id: 30
			published: true
			group_ids: [1337]
		meeting/30:
			enable_anonymous: true
			anonymous_group_id: 1337
		`,
		withPerms(30),
		withRequestUser(0),
	)

	testCase(
		"anonymous, published for another group",
		t,
		f,
		false,
		`---
		organization/1/enable_anonymous: true
		gruene_custom_page/1:
			meeting_id: 30
			published: true
			group_ids: [7]
		meeting/30:
			enable_anonymous: true
			anonymous_group_id: 1337
		`,
		withPerms(30),
		withRequestUser(0),
	)

	testCase(
		"anonymous, public access off",
		t,
		f,
		false,
		`---
		organization/1/enable_anonymous: true
		gruene_custom_page/1:
			meeting_id: 30
			published: true
		meeting/30:
			enable_anonymous: false
			anonymous_group_id: 1337
		`,
		withRequestUser(0),
	)
}

// TestMeetingMediafileGrueneCustomPage tests that everybody who can see a
// custom page can see its files.
func TestMeetingMediafileGrueneCustomPage(t *testing.T) {
	f := collection.MeetingMediafile{}.Modes("A")

	testCase(
		"file on a published page",
		t,
		f,
		true,
		`---
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
			gruene_custom_page_ids: [5]
		gruene_custom_page/5:
			meeting_id: 30
			published: true
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"file on a page of another group",
		t,
		f,
		false,
		`---
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
			gruene_custom_page_ids: [5]
		gruene_custom_page/5:
			meeting_id: 30
			published: true
			group_ids: [7]
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"file on an unpublished page",
		t,
		f,
		false,
		`---
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
			gruene_custom_page_ids: [5]
		gruene_custom_page/5:
			meeting_id: 30
			published: false
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"one of two pages is visible",
		t,
		f,
		true,
		`---
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
			gruene_custom_page_ids: [5, 6]
		gruene_custom_page/5:
			meeting_id: 30
			published: false
		gruene_custom_page/6:
			meeting_id: 30
			published: true
			group_ids: [1337]
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"file without page",
		t,
		f,
		false,
		`---
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"anonymous, file on a public page",
		t,
		f,
		true,
		`---
		organization/1/enable_anonymous: true
		meeting_mediafile/1:
			meeting_id: 30
			is_public: false
			gruene_custom_page_ids: [5]
		gruene_custom_page/5:
			meeting_id: 30
			published: true
		meeting/30:
			enable_anonymous: true
			anonymous_group_id: 1337
		`,
		withPerms(30),
		withRequestUser(0),
	)
}

// TestMediafileGrueneCustomPage tests downloads: the media service asks the
// autoupdate service for mediafile/<id>/id.
func TestMediafileGrueneCustomPage(t *testing.T) {
	f := collection.Mediafile{}.Modes("A")

	testCase(
		"file on a published page",
		t,
		f,
		true,
		`---
		mediafile/1:
			owner_id: meeting/30
			meeting_mediafile_ids: [2]
		meeting_mediafile/2:
			meeting_id: 30
			mediafile_id: 1
			is_public: false
			gruene_custom_page_ids: [5]
		gruene_custom_page/5:
			meeting_id: 30
			published: true
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)

	testCase(
		"file on an unpublished page",
		t,
		f,
		false,
		`---
		mediafile/1:
			owner_id: meeting/30
			meeting_mediafile_ids: [2]
		meeting_mediafile/2:
			meeting_id: 30
			mediafile_id: 1
			is_public: false
			gruene_custom_page_ids: [5]
		gruene_custom_page/5:
			meeting_id: 30
			published: false
		meeting/30:
			committee_id: 300
			group_ids: [1337]
		group/1337/meeting_user_ids: [10]
		`,
		withPerms(30),
	)
}
