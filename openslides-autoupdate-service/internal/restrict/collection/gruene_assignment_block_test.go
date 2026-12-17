package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
	"github.com/OpenSlides/openslides-go/perm"
)

// TestGrueneAssignmentBlockModeA tests the restriction of election blocks
// (fork of Bündnis 90/Die Grünen, Weiterentwicklungen III, 1).
func TestGrueneAssignmentBlockModeA(t *testing.T) {
	f := collection.GrueneAssignmentBlock{}.Modes("A")

	testCase(
		"no perms",
		t,
		f,
		false,
		`---
		gruene_assignment_block/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(30),
	)

	testCase(
		"assignment.can_see",
		t,
		f,
		true,
		`---
		gruene_assignment_block/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(30, perm.AssignmentCanSee),
	)

	testCase(
		"assignment.can_manage",
		t,
		f,
		true,
		`---
		gruene_assignment_block/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(30, perm.AssignmentCanManage),
	)

	testCase(
		"assignment.can_see in another meeting",
		t,
		f,
		false,
		`---
		gruene_assignment_block/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(31, perm.AssignmentCanSee),
	)
}
