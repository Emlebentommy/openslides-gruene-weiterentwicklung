package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
	"github.com/OpenSlides/openslides-go/perm"
)

// TestMotionModeFGruene tests the restriction of motion/gruene_body_contact
// (fork of Bündnis 90/Die Grünen, Wunsch 2).
func TestMotionModeFGruene(t *testing.T) {
	f := collection.Motion{}.Modes("F")

	testCase(
		"no permissions",
		t,
		f,
		false,
		`---
		motion/1:
			id: 1
			meeting_id: 30

		meeting/30/locked_from_inside: false
		`,
	)

	testCase(
		"motion.can_see only",
		t,
		f,
		false,
		`---
		motion/1:
			meeting_id: 30
			state_id: 3

		motion_state/3/id: 3
		`,
		withPerms(30, perm.MotionCanSee),
	)

	testCase(
		"motion.can_manage_metadata is not enough",
		t,
		f,
		false,
		`---
		motion/1:
			meeting_id: 30
			state_id: 3

		motion_state/3/id: 3
		`,
		withPerms(30, perm.MotionCanSee, perm.MotionCanManageMetadata),
	)

	testCase(
		"motion.can_manage",
		t,
		f,
		true,
		`---
		motion/1:
			meeting_id: 30
			state_id: 3

		motion_state/3/id: 3
		`,
		withPerms(30, perm.MotionCanSee, perm.MotionCanManage),
	)

	testCase(
		"submitter",
		t,
		f,
		true,
		`---
		motion/1:
			meeting_id: 30
			state_id: 3
			submitter_ids: [4]

		motion_state/3/id: 3
		motion_submitter/4/meeting_user_id: 10
		meeting_user/10/user_id: 1
		`,
		withPerms(30, perm.MotionCanSee),
	)

	testCase(
		"other submitter",
		t,
		f,
		false,
		`---
		motion/1:
			meeting_id: 30
			state_id: 3
			submitter_ids: [4]

		motion_state/3/id: 3
		motion_submitter/4/meeting_user_id: 20
		meeting_user/20/user_id: 2
		`,
		withPerms(30, perm.MotionCanSee),
	)

	testCase(
		"submitter who can not see the motion",
		t,
		f,
		false,
		`---
		motion/1:
			meeting_id: 30
			state_id: 3
			submitter_ids: [4]

		motion_state/3/id: 3
		motion_submitter/4/meeting_user_id: 10
		meeting_user/10/user_id: 1

		meeting/30/locked_from_inside: false
		`,
		withPerms(30),
	)

	testCase(
		"meeting admin",
		t,
		f,
		true,
		`---
		motion/1:
			meeting_id: 30
			state_id: 3

		motion_state/3/id: 3

		meeting/30/admin_group_id: 13
		user/1/meeting_user_ids: [10]
		meeting_user/10:
			group_ids: [13]
			meeting_id: 30
		`,
	)
}
