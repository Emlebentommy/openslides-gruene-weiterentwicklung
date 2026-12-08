package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
	"github.com/OpenSlides/openslides-go/perm"
)

// GRUENE (Änderungswunsch Ä4): mode B restricts speaker/gruene_speaking_time.

const grueneSpeakerOtherUser = `---
speaker/1:
	list_of_speakers_id: 15
	meeting_id: 30
	meeting_user_id: 4040

meeting_user/4040/user_id: 404

list_of_speakers/15:
	id: 15
	meeting_id: 30
	content_object_id: topic/5

topic/5/meeting_id: 30
`

const grueneSpeakerRequestUser = `---
speaker/1:
	list_of_speakers_id: 15
	meeting_id: 30
	meeting_user_id: 10

meeting_user/10/user_id: 1

list_of_speakers/15:
	id: 15
	meeting_id: 30
	content_object_id: topic/5

topic/5/meeting_id: 30
`

func TestSpeakerGrueneModeB(t *testing.T) {
	f := collection.Speaker{}.Modes("B")

	testCase(
		"no perms",
		t,
		f,
		false,
		grueneSpeakerOtherUser,
	)

	testCase(
		"can see list of speakers, other user",
		t,
		f,
		false,
		grueneSpeakerOtherUser,
		withPerms(30, perm.ListOfSpeakersCanSee),
	)

	testCase(
		"can see list of speakers and speaking times",
		t,
		f,
		true,
		grueneSpeakerOtherUser,
		withPerms(30, perm.ListOfSpeakersCanSee, perm.ListOfSpeakersGrueneCanSeeSpeakingTime),
	)

	testCase(
		"can manage speaking times includes seeing them",
		t,
		f,
		true,
		grueneSpeakerOtherUser,
		withPerms(30, perm.ListOfSpeakersCanSee, perm.ListOfSpeakersGrueneCanManageSpeakingTime),
	)

	testCase(
		"can manage list of speakers includes seeing speaking times",
		t,
		f,
		true,
		grueneSpeakerOtherUser,
		withPerms(30, perm.ListOfSpeakersCanManage),
	)

	testCase(
		"can see speaking times without seeing the list of speakers",
		t,
		f,
		false,
		grueneSpeakerOtherUser,
		withPerms(30, perm.ListOfSpeakersGrueneCanSeeSpeakingTime),
	)

	testCase(
		"own speaker with can see list of speakers",
		t,
		f,
		true,
		grueneSpeakerRequestUser,
		withPerms(30, perm.ListOfSpeakersCanSee),
	)

	testCase(
		"own speaker with can be speaker",
		t,
		f,
		true,
		grueneSpeakerRequestUser,
		withPerms(30, perm.ListOfSpeakersCanBeSpeaker),
	)

	testCase(
		"own speaker without perms",
		t,
		f,
		false,
		grueneSpeakerRequestUser,
	)

	testCase(
		"anonymous",
		t,
		f,
		false,
		`---
		speaker/1:
			list_of_speakers_id: 15
			meeting_id: 30

		list_of_speakers/15:
			id: 15
			meeting_id: 30
			content_object_id: topic/5

		topic/5/meeting_id: 30
		meeting/30/enable_anonymous: true
		meeting/30/anonymous_group_id: 7
		group/7/permissions: ["list_of_speakers.can_see"]
		`,
		withRequestUser(0),
	)

	testCaseMulti(
		"several speakers, only the own one",
		t,
		f,
		[]int{1, 2, 3},
		[]int{2},
		`---
		speaker/1:
			list_of_speakers_id: 15
			meeting_id: 30
			meeting_user_id: 4040
		speaker/2:
			list_of_speakers_id: 15
			meeting_id: 30
			meeting_user_id: 10
		speaker/3:
			list_of_speakers_id: 15
			meeting_id: 30

		meeting_user/4040/user_id: 404
		meeting_user/10/user_id: 1

		list_of_speakers/15:
			id: 15
			meeting_id: 30
			content_object_id: topic/5

		topic/5/meeting_id: 30
		`,
		withPerms(30, perm.ListOfSpeakersCanSee),
	)

	testCaseMulti(
		"several speakers with can see speaking times",
		t,
		f,
		[]int{1, 2, 3},
		[]int{1, 2, 3},
		`---
		speaker/1:
			list_of_speakers_id: 15
			meeting_id: 30
			meeting_user_id: 4040
		speaker/2:
			list_of_speakers_id: 15
			meeting_id: 30
			meeting_user_id: 10
		speaker/3:
			list_of_speakers_id: 15
			meeting_id: 30

		meeting_user/4040/user_id: 404
		meeting_user/10/user_id: 1

		list_of_speakers/15:
			id: 15
			meeting_id: 30
			content_object_id: topic/5

		topic/5/meeting_id: 30
		`,
		withPerms(30, perm.ListOfSpeakersCanSee, perm.ListOfSpeakersGrueneCanSeeSpeakingTime),
	)
}
