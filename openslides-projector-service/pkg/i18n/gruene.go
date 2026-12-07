package i18n

// GRUENE: Translations of the texts of the Gruene fork.
//
// They are in locale/<lang>/gruene.po instead of default.po, so that upstream
// updates of default.po never conflict with them.

import "github.com/leonelquinteros/gotext"

const grueneDomain = "gruene"

// addGrueneDomain loads locale/<lang>/gruene.po without changing the domain
// that Get uses.
func addGrueneDomain(locale *gotext.Locale) {
	defaultDomain := locale.GetDomain()
	locale.AddDomain(grueneDomain)
	locale.SetDomain(defaultDomain)
}

// GrueneGet translates a text of the Gruene fork. Custom translations of the
// meeting apply as in Get.
func (p *ProjectorLocale) GrueneGet(str string, vars ...any) string {
	str = p.locale.GetD(grueneDomain, str, vars...)

	if custom, ok := p.customTranslations[str]; ok {
		return custom
	}

	return str
}
