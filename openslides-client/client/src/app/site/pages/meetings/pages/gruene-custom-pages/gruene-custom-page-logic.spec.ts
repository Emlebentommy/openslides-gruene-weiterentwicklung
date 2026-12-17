// GRUENE: Eigene Seiten (Wunsch 5)
import {
    GRUENE_FRAME_HEIGHT_MESSAGE,
    GRUENE_MAX_HEIGHT,
    GRUENE_MIN_HEIGHT,
    GRUENE_PAGE_DEFAULT_ICON,
    grueneBuildHtmlSrcdoc,
    grueneClampHeight,
    grueneCleanBlocks,
    GrueneDraftBlock,
    grueneDraftBlocks,
    grueneExternalUrl,
    grueneFileKind,
    grueneFindBlockProblem,
    grueneIsForeignOrigin,
    grueneIsValidUrl,
    grueneMenuIcon,
    GrueneMenuPage,
    grueneMenuPages,
    grueneMove,
    grueneNewBlock,
    grueneSortPages,
    grueneUrlHost
} from './gruene-custom-page-logic';

describe(`gruene custom page logic`, () => {
    const page = (id: number, values: Partial<GrueneMenuPage> = {}): GrueneMenuPage => ({
        id,
        meeting_id: 1,
        title: `Page ${id}`,
        weight: id * 10,
        published: true,
        group_ids: [],
        ...values
    });

    describe(`menu`, () => {
        const inGroup2 = (groupIds: number[]): boolean => groupIds.includes(2);

        it(`sorts by weight, then by id`, () => {
            const pages = [page(3, { weight: 5 }), page(1, { weight: 5 }), page(2, { weight: 1 })];
            expect(grueneSortPages(pages).map(p => p.id)).toEqual([2, 1, 3]);
            expect(pages.map(p => p.id)).toEqual([3, 1, 2]);
        });

        it(`shows published pages for everybody and for the own groups`, () => {
            const pages = [
                page(1),
                page(2, { published: false }),
                page(3, { group_ids: [2, 5] }),
                page(4, { group_ids: [5] }),
                page(5, { meeting_id: 7 }),
                page(6, { title: `` })
            ];
            expect(grueneMenuPages(pages, 1, inGroup2).map(p => p.id)).toEqual([1, 3]);
        });

        it(`shows nothing outside of a meeting`, () => {
            expect(grueneMenuPages([page(1)], null, inGroup2)).toEqual([]);
        });

        it(`shows all published pages to admins`, () => {
            const pages = [page(1, { group_ids: [5] }), page(2, { published: false })];
            expect(grueneMenuPages(pages, 1, () => true).map(p => p.id)).toEqual([1]);
        });

        it(`uses a default icon`, () => {
            expect(grueneMenuIcon(`handshake`)).toBe(`handshake`);
            expect(grueneMenuIcon(null)).toBe(GRUENE_PAGE_DEFAULT_ICON);
            expect(grueneMenuIcon(`Bad Icon`)).toBe(GRUENE_PAGE_DEFAULT_ICON);
        });
    });

    describe(`heights and addresses`, () => {
        it(`clamps heights`, () => {
            expect(grueneClampHeight(400)).toBe(400);
            expect(grueneClampHeight(`320`)).toBe(320);
            expect(grueneClampHeight(10)).toBe(GRUENE_MIN_HEIGHT);
            expect(grueneClampHeight(99999)).toBe(GRUENE_MAX_HEIGHT);
            expect(grueneClampHeight(12.6)).toBe(GRUENE_MIN_HEIGHT);
            expect(grueneClampHeight(120.4)).toBe(120);
            expect(grueneClampHeight(`abc`)).toBeNull();
            expect(grueneClampHeight(``)).toBeNull();
            expect(grueneClampHeight(undefined)).toBeNull();
            expect(grueneClampHeight(Number.NaN)).toBeNull();
        });

        it(`accepts only absolute http and https addresses`, () => {
            expect(grueneIsValidUrl(`https://gruene.de/seite?x=1`)).toBe(true);
            expect(grueneIsValidUrl(` http://example.org `)).toBe(true);
            expect(grueneIsValidUrl(`javascript:alert(1)`)).toBe(false);
            expect(grueneIsValidUrl(`data:text/html,hi`)).toBe(false);
            expect(grueneIsValidUrl(`/system/media/get/1`)).toBe(false);
            expect(grueneIsValidUrl(`https://exa mple.org`)).toBe(false);
            expect(grueneIsValidUrl(`https://example.org/\tx`)).toBe(false);
            expect(grueneIsValidUrl(``)).toBe(false);
            expect(grueneIsValidUrl(`https://example.org/` + `x`.repeat(2000))).toBe(false);
        });

        it(`detects foreign origins`, () => {
            const own = `https://openslides.example.org`;
            expect(grueneIsForeignOrigin(`https://www.youtube-nocookie.com/embed/x`, own)).toBe(true);
            expect(grueneIsForeignOrigin(`http://openslides.example.org/page`, own)).toBe(true);
            expect(grueneIsForeignOrigin(`https://openslides.example.org/1/agenda`, own)).toBe(false);
            expect(grueneIsForeignOrigin(`https://openslides.example.org:443/x`, own)).toBe(false);
            expect(grueneIsForeignOrigin(`/1/agenda`, own)).toBe(false);
            expect(grueneIsForeignOrigin(`javascript:alert(1)`, own)).toBe(false);
            expect(grueneIsForeignOrigin(`https://`, own)).toBe(false);
        });
    });

    it(`tells how to show a file`, () => {
        expect(grueneFileKind(`image/png`)).toBe(`image`);
        expect(grueneFileKind(`IMAGE/JPEG`)).toBe(`image`);
        expect(grueneFileKind(`video/mp4`)).toBe(`video`);
        expect(grueneFileKind(`audio/mpeg`)).toBe(`audio`);
        expect(grueneFileKind(`application/pdf`)).toBe(`pdf`);
        expect(grueneFileKind(`application/zip`)).toBe(`file`);
        expect(grueneFileKind(undefined)).toBe(`file`);
    });

    describe(`html blocks`, () => {
        it(`adds a document head, the height script and the colors`, () => {
            const doc = grueneBuildHtmlSrcdoc(`<p>Hallo</p>`, `frame-1`, {
                color: `rgb(255, 255, 255)`,
                fontFamily: `Roboto, sans-serif`
            });
            expect(doc.startsWith(`<!DOCTYPE html>`)).toBe(true);
            expect(doc).toContain(`<base target="_blank">`);
            expect(doc).toContain(`body{margin:0;color:rgb(255, 255, 255);font-family:Roboto, sans-serif}`);
            expect(doc).toContain(`<p>Hallo</p>`);
            expect(doc).toContain(`"frame-1"`);
            expect(doc).toContain(GRUENE_FRAME_HEIGHT_MESSAGE);
            expect(doc.trim().endsWith(`</script>`)).toBe(true);
        });

        it(`keeps own documents and escapes values`, () => {
            const doc = grueneBuildHtmlSrcdoc(`<!doctype html><html><body>x</body></html>`, `a</script>b`, {
                color: `red;}</style><script>`
            });
            expect(doc.startsWith(`<!doctype html>`)).toBe(true);
            expect(doc).not.toContain(`<base`);
            expect(doc).not.toContain(`a</script>b`);
            expect(doc).toContain(`a\\u003c/script>b`);
            const styled = grueneBuildHtmlSrcdoc(`x`, `f`, { color: `red;}</style><script>` });
            expect(styled).toContain(`color:red/stylescript`);
            expect(styled).not.toContain(`</style><script>`);
        });
    });

    describe(`blocks`, () => {
        it(`creates new blocks`, () => {
            expect(grueneNewBlock(`text`)).toEqual({ type: `text`, text: `` });
            expect(grueneNewBlock(`media`)).toEqual({ type: `media`, meeting_mediafile_id: null, caption: `` });
            expect(grueneNewBlock(`gallery`)).toEqual({ type: `gallery`, size: `medium`, items: [] });
            expect(grueneNewBlock(`html`)).toEqual({ type: `html`, code: ``, height: null });
            expect(grueneNewBlock(`iframe`)).toEqual({ type: `iframe`, url: ``, title: ``, height: 600 });
        });

        it(`copies stored blocks for editing`, () => {
            const stored = [{ type: `gallery` as const, size: `small` as const, items: [{ meeting_mediafile_id: 3 }] }];
            const drafts = grueneDraftBlocks(stored);
            expect(drafts).toEqual(stored);
            (drafts[0] as any).items[0].meeting_mediafile_id = 4;
            expect(stored[0].items[0].meeting_mediafile_id).toBe(3);
            expect(grueneDraftBlocks(null)).toEqual([]);
        });

        it(`finds problems like the backend`, () => {
            const problem = (blocks: GrueneDraftBlock[]): string | undefined => grueneFindBlockProblem(blocks)?.message;
            expect(problem([grueneNewBlock(`text`), grueneNewBlock(`html`)])).toBeUndefined();
            expect(grueneFindBlockProblem([grueneNewBlock(`text`), grueneNewBlock(`media`)])).toEqual({
                message: `Block {{number}} needs a file.`,
                params: { number: 2 }
            });
            expect(problem([{ type: `gallery`, size: `small`, items: [{ meeting_mediafile_id: null }] }])).toBe(
                `Block {{number}} needs a file.`
            );
            expect(
                problem([{ type: `gallery`, size: `small`, items: [{ meeting_mediafile_id: 2, url: `ftp://x` }] }])
            ).toBe(`The address in block {{number}} must start with http:// or https://.`);
            expect(
                problem([{ type: `gallery`, size: `small`, items: [{ meeting_mediafile_id: 2, url: `  ` }] }])
            ).toBeUndefined();
            expect(problem([grueneNewBlock(`iframe`)])).toBe(`Block {{number}} needs an address.`);
            expect(problem([{ type: `iframe`, url: `javascript:alert(1)` }])).toBe(
                `The address in block {{number}} must start with http:// or https://.`
            );
            expect(problem([{ type: `iframe`, url: `https://example.org`, height: 20 }])).toBe(
                `The height in block {{number}} must be between {{min}} and {{max}} pixels.`
            );
            expect(problem([{ type: `html`, code: `x`, height: `12.5` }])).toBe(
                `The height in block {{number}} must be between {{min}} and {{max}} pixels.`
            );
            expect(problem([{ type: `html`, code: `x`, height: `` }])).toBeUndefined();
            expect(problem(Array.from({ length: 101 }, () => grueneNewBlock(`text`)))).toBe(
                `A page can have at most {{max}} blocks.`
            );
        });

        it(`cleans blocks for the backend`, () => {
            const blocks: GrueneDraftBlock[] = [
                { type: `text`, text: `<p>Hallo</p>` },
                { type: `media`, meeting_mediafile_id: 4, caption: `  ` },
                {
                    type: `gallery`,
                    size: `large`,
                    items: [{ meeting_mediafile_id: 5, caption: ` Logo `, url: ` https://gruene.de ` }]
                },
                { type: `html`, code: `<b>x</b>`, height: `` },
                { type: `html`, code: `<b>y</b>`, height: `300` },
                { type: `iframe`, url: ` https://example.org `, title: ``, height: 450 }
            ];
            expect(grueneCleanBlocks(blocks)).toEqual([
                { type: `text`, text: `<p>Hallo</p>` },
                { type: `media`, meeting_mediafile_id: 4 },
                {
                    type: `gallery`,
                    size: `large`,
                    items: [{ meeting_mediafile_id: 5, caption: `Logo`, url: `https://gruene.de` }]
                },
                { type: `html`, code: `<b>x</b>` },
                { type: `html`, code: `<b>y</b>`, height: 300 },
                { type: `iframe`, url: `https://example.org`, height: 450 }
            ]);
        });

        it(`moves entries`, () => {
            expect(grueneMove([1, 2, 3], 0, 2)).toEqual([2, 3, 1]);
            expect(grueneMove([1, 2, 3], 2, 1)).toEqual([1, 3, 2]);
            const list = [1, 2];
            expect(grueneMove(list, 0, 5)).toBe(list);
        });
    });

    // Ä3 (Weiterentwicklungen II): Seiten als externe Links
    describe(`link pages`, () => {
        it(`takes only http and https addresses`, () => {
            expect(grueneExternalUrl({ external_url: ` https://gruene.de/ldk ` })).toBe(`https://gruene.de/ldk`);
            expect(grueneExternalUrl({ external_url: `http://x.de` })).toBe(`http://x.de`);
            expect(grueneExternalUrl({ external_url: `javascript:alert(1)` })).toBeNull();
            expect(grueneExternalUrl({ external_url: `/1/motions` })).toBeNull();
            expect(grueneExternalUrl({ external_url: `` })).toBeNull();
            expect(grueneExternalUrl({ external_url: null })).toBeNull();
            expect(grueneExternalUrl({})).toBeNull();
            expect(grueneExternalUrl(null)).toBeNull();
        });

        it(`shows the host of an address`, () => {
            expect(grueneUrlHost(`https://antraege.gruene.de/ldk?x=1`)).toBe(`antraege.gruene.de`);
            expect(grueneUrlHost(`kein Link`)).toBe(`kein Link`);
            expect(grueneUrlHost(null)).toBe(``);
        });

        it(`puts published link pages into the menu like other pages`, () => {
            const pages = [page(1, { external_url: `https://gruene.de` }), page(2, { published: false })];
            expect(grueneMenuPages(pages, 1, () => false).map(found => found.id)).toEqual([1]);
        });
    });
});
