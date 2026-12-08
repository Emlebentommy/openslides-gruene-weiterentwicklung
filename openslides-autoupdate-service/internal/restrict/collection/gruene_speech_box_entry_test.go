package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
	"github.com/OpenSlides/openslides-go/perm"
)

// GRUENE: Redeboxen (Weiterentwicklungen II).

const grueneSpeechBoxEntryOtherUser = `---
gruene_speech_box_entry/1:
	list_of_speakers_id: 15
	meeting_id: 30
	meeting_user_id: 4040

meeting_user/4040/user_id: 404
`

const grueneSpeechBoxEntryRequestUser = `---
gruene_speech_box_entry/1:
	list_of_speakers_id: 15
	meeting_id: 30
	meeting_user_id: 10

meeting_user/10/user_id: 1
`

const grueneSpeechBoxEntriesMixed = `---
gruene_speech_box_entry/1:
	list_of_speakers_id: 15
	meeting_id: 30
	meeting_user_id: 4040
gruene_speech_box_entry/2:
	list_of_speakers_id: 15
	meeting_id: 30
	meeting_user_id: 10
gruene_speech_box_entry/3:
	list_of_speakers_id: 15
	meeting_id: 30
	meeting_user_id: 5050

meeting_user/4040/user_id: 404
meeting_user/10/user_id: 1
meeting_user/5050/user_id: 505
`

func TestGrueneSpeechBoxEntryModeA(t *testing.T) {
	f := collection.GrueneSpeechBoxEntry{}.Modes("A")

	testCase(
		"no perms",
		t,
		f,
		false,
		grueneSpeechBoxEntryOtherUser,
	)

	testCase(
		"can see list of speakers",
		t,
		f,
		true,
		grueneSpeechBoxEntryOtherUser,
		withPerms(30, perm.ListOfSpeakersCanSee),
	)

	testCase(
		"can be speaker, other user",
		t,
		f,
		false,
		grueneSpeechBoxEntryOtherUser,
		withPerms(30, perm.ListOfSpeakersCanBeSpeaker),
	)

	testCase(
		"can be speaker, own entry",
		t,
		f,
		true,
		grueneSpeechBoxEntryRequestUser,
		withPerms(30, perm.ListOfSpeakersCanBeSpeaker),
	)

	testCase(
		"own entry without perms",
		t,
		f,
		false,
		grueneSpeechBoxEntryRequestUser,
	)

	testCase(
		"anonymous with can see",
		t,
		f,
		true,
		`---
		gruene_speech_box_entry/1:
			list_of_speakers_id: 15
			meeting_id: 30
			meeting_user_id: 4040

		meeting_user/4040/user_id: 404
		organization/1/enable_anonymous: true
		meeting/30/enable_anonymous: true
		meeting/30/anonymous_group_id: 7
		group/7/permissions: ["list_of_speakers.can_see"]
		`,
		withRequestUser(0),
	)

	testCaseMulti(
		"several entries with can be speaker, only the own one",
		t,
		f,
		[]int{1, 2, 3},
		[]int{2},
		grueneSpeechBoxEntriesMixed,
		withPerms(30, perm.ListOfSpeakersCanBeSpeaker),
	)
}

func TestGrueneSpeechBoxEntryModeB(t *testing.T) {
	f := collection.GrueneSpeechBoxEntry{}.Modes("B")

	testCase(
		"no perms",
		t,
		f,
		false,
		grueneSpeechBoxEntryOtherUser,
	)

	testCase(
		"can see list of speakers, other user",
		t,
		f,
		false,
		grueneSpeechBoxEntryOtherUser,
		withPerms(30, perm.ListOfSpeakersCanSee),
	)

	testCase(
		"can manage list of speakers",
		t,
		f,
		true,
		grueneSpeechBoxEntryOtherUser,
		withPerms(30, perm.ListOfSpeakersCanManage),
	)

	testCase(
		"own entry with can see",
		t,
		f,
		true,
		grueneSpeechBoxEntryRequestUser,
		withPerms(30, perm.ListOfSpeakersCanSee),
	)

	testCase(
		"own entry with can be speaker",
		t,
		f,
		true,
		grueneSpeechBoxEntryRequestUser,
		withPerms(30, perm.ListOfSpeakersCanBeSpeaker),
	)

	testCase(
		"own entry without perms",
		t,
		f,
		false,
		grueneSpeechBoxEntryRequestUser,
	)

	testCase(
		"anonymous with can see",
		t,
		f,
		false,
		`---
		gruene_speech_box_entry/1:
			list_of_speakers_id: 15
			meeting_id: 30
			meeting_user_id: 4040

		meeting_user/4040/user_id: 404
		organization/1/enable_anonymous: true
		meeting/30/enable_anonymous: true
		meeting/30/anonymous_group_id: 7
		group/7/permissions: ["list_of_speakers.can_see"]
		`,
		withRequestUser(0),
	)

	testCaseMulti(
		"several entries with can see, only the own one",
		t,
		f,
		[]int{1, 2, 3},
		[]int{2},
		grueneSpeechBoxEntriesMixed,
		withPerms(30, perm.ListOfSpeakersCanSee),
	)

	testCaseMulti(
		"several entries with can manage",
		t,
		f,
		[]int{1, 2, 3},
		[]int{1, 2, 3},
		grueneSpeechBoxEntriesMixed,
		withPerms(30, perm.ListOfSpeakersCanManage),
	)
}
