package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
	"github.com/OpenSlides/openslides-go/perm"
)

// TestGrueneSherpaRuleModeA tests the restriction of Sherpa rules (fork of
// Bündnis 90/Die Grünen, Wunsch 3).
func TestGrueneSherpaRuleModeA(t *testing.T) {
	f := collection.GrueneSherpaRule{}.Modes("A")

	testCase(
		"no perms",
		t,
		f,
		false,
		`---
		gruene_sherpa_rule/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(30),
	)

	testCase(
		"user.can_manage",
		t,
		f,
		true,
		`---
		gruene_sherpa_rule/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(30, perm.UserCanManage),
	)

	testCase(
		"user.can_manage in another meeting",
		t,
		f,
		false,
		`---
		gruene_sherpa_rule/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(31, perm.UserCanManage),
	)

	testCase(
		"OML can manage users",
		t,
		f,
		true,
		`---
		user/1/organization_management_level: can_manage_users
		gruene_sherpa_rule/1/meeting_id: 30
		`,
		withRequestUser(1),
	)

	testCase(
		"anonymous",
		t,
		f,
		false,
		`---
		gruene_sherpa_rule/1/meeting_id: 30
		meeting/30:
			committee_id: 300
			enable_anonymous: true
		`,
		withRequestUser(0),
	)
}

// TestGrueneGroupModeB tests the group fields about Sherpa rules.
func TestGrueneGroupModeB(t *testing.T) {
	f := collection.Group{}.Modes("B")

	testCase(
		"no perms",
		t,
		f,
		false,
		`---
		group/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(30),
	)

	testCase(
		"user.can_manage",
		t,
		f,
		true,
		`---
		group/1/meeting_id: 30
		meeting/30/committee_id: 300
		`,
		withPerms(30, perm.UserCanManage),
	)
}
