package collection_test

import (
	"testing"

	"github.com/OpenSlides/openslides-autoupdate-service/internal/restrict/collection"
)

// TestGrueneAiAccessModeA tests that only superadmins see AI accesses (fork of
// Bündnis 90/Die Grünen, Wunsch 13).
func TestGrueneAiAccessModeA(t *testing.T) {
	f := collection.GrueneAiAccess{}.Modes("A")

	testCase(
		"public access",
		t,
		f,
		false,
		`gruene_ai_access/1/id: 1`,
		withRequestUser(0),
	)

	testCase(
		"logged in",
		t,
		f,
		false,
		`gruene_ai_access/1/id: 1`,
	)

	testCase(
		"organization admin",
		t,
		f,
		false,
		`---
		gruene_ai_access/1/id: 1
		user/1/organization_management_level: can_manage_organization
		`,
	)

	testCase(
		"superadmin",
		t,
		f,
		true,
		`---
		gruene_ai_access/1/id: 1
		user/1/organization_management_level: superadmin
		`,
	)
}

// TestGrueneAiAccessModeB tests that nobody sees the hash of the key.
func TestGrueneAiAccessModeB(t *testing.T) {
	f := collection.GrueneAiAccess{}.Modes("B")

	testCase(
		"superadmin",
		t,
		f,
		false,
		`---
		gruene_ai_access/1/id: 1
		user/1/organization_management_level: superadmin
		`,
	)
}
