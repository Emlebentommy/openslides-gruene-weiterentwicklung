// GRUENE: Eigene Seiten (Wunsch 5)
//
// Plain functions for the custom pages, without Angular, so that karma can
// test them on their own. The backend checks the same rules again
// (openslides-backend/.../gruene_custom_page/content.py).
import { Id } from '@app/domain/definitions/key-types';
import {
    GrueneCustomPageBlock,
    GrueneCustomPageBlockType,
    GrueneGallerySize,
    GrueneHtmlBlock,
    GrueneIframeBlock,
    GrueneTextBlock
} from '@app/domain/models/gruene-custom-pages/gruene-custom-page';

export const GRUENE_PAGE_DEFAULT_ICON = `article`;
export const GRUENE_MIN_HEIGHT = 50;
export const GRUENE_MAX_HEIGHT = 5000;
export const GRUENE_DEFAULT_IFRAME_HEIGHT = 600;
export const GRUENE_MAX_CAPTION_LENGTH = 500;
export const GRUENE_MAX_IFRAME_TITLE_LENGTH = 200;
export const GRUENE_MAX_URL_LENGTH = 2000;
export const GRUENE_MAX_BLOCKS = 100;
export const GRUENE_MAX_GALLERY_ITEMS = 100;

/**
 * The type of the message an HTML block sends to the page with the height of
 * its content.
 */
export const GRUENE_FRAME_HEIGHT_MESSAGE = `gruene-custom-page-frame-height`;

/**
 * Icons offered for the menu entry of a page. All of them exist in the icon
 * font of the client (material-design-icons-iconfont).
 */
export const GRUENE_PAGE_ICONS: string[] = [
    `article`,
    `info`,
    `help`,
    `contact_support`,
    `support_agent`,
    `question_answer`,
    `forum`,
    `campaign`,
    `newspaper`,
    `feed`,
    `description`,
    `menu_book`,
    `event`,
    `schedule`,
    `how_to_vote`,
    `gavel`,
    `groups`,
    `emoji_people`,
    `volunteer_activism`,
    `handshake`,
    `favorite`,
    `star`,
    `celebration`,
    `storefront`,
    `attach_money`,
    `photo_library`,
    `video_library`,
    `map`,
    `place`,
    `directions_bus`,
    `train`,
    `local_parking`,
    `hotel`,
    `restaurant`,
    `local_cafe`,
    `wifi`,
    `accessible`,
    `child_care`,
    `local_hospital`,
    `eco`,
    `park`,
    `lightbulb`,
    `public`,
    `link`,
    `web`,
    `dashboard_customize`
];

/**
 * Minimal width of one picture in a gallery, in pixels.
 */
export const GRUENE_GALLERY_MIN_WIDTH: Record<GrueneGallerySize, number> = {
    small: 120,
    medium: 200,
    large: 320
};

export const GRUENE_GALLERY_SIZES: GrueneGallerySize[] = [`small`, `medium`, `large`];

export const GRUENE_BLOCK_TYPES: GrueneCustomPageBlockType[] = [`text`, `media`, `gallery`, `html`, `iframe`];

/**
 * What the menu needs of a page.
 */
export interface GrueneMenuPage {
    id: Id;
    meeting_id: Id;
    title: string;
    icon?: string | null;
    weight?: number;
    published?: boolean;
    group_ids?: Id[];
    /** Ä3: The address if the page is a link. */
    external_url?: string | null;
}

/**
 * Sorts pages like the menu: by weight, then by id.
 */
export function grueneSortPages<T extends { id: Id; weight?: number }>(pages: T[]): T[] {
    return [...pages].sort((a, b) => (a.weight ?? 0) - (b.weight ?? 0) || a.id - b.id);
}

/**
 * Tells if a page belongs in the menu of the operator: it is published and
 * has no groups or the operator is in one of them. `isInGroups` is true for
 * admins, as in OperatorService.isInGroupIds.
 */
export function grueneShowInMenu(page: GrueneMenuPage, isInGroups: (groupIds: Id[]) => boolean): boolean {
    if (!page.published) {
        return false;
    }
    const groupIds = page.group_ids ?? [];
    return !groupIds.length || isInGroups(groupIds);
}

/**
 * The pages of a meeting for the menu, sorted.
 */
export function grueneMenuPages<T extends GrueneMenuPage>(
    pages: T[],
    meetingId: Id | null,
    isInGroups: (groupIds: Id[]) => boolean
): T[] {
    if (!meetingId) {
        return [];
    }
    return grueneSortPages(
        pages.filter(page => page.meeting_id === meetingId && !!page.title && grueneShowInMenu(page, isInGroups))
    );
}

/**
 * The icon of the menu entry of a page.
 */
export function grueneMenuIcon(icon: string | null | undefined): string {
    return icon && /^[a-z0-9_]{1,64}$/.test(icon) ? icon : GRUENE_PAGE_DEFAULT_ICON;
}

/**
 * Keeps a height in the allowed range. Returns null for values that are not
 * a number.
 */
export function grueneClampHeight(height: unknown): number | null {
    const value = typeof height === `string` && height.trim() !== `` ? Number(height) : height;
    if (typeof value !== `number` || !Number.isFinite(value)) {
        return null;
    }
    return Math.min(GRUENE_MAX_HEIGHT, Math.max(GRUENE_MIN_HEIGHT, Math.round(value)));
}

/**
 * Tells if an address is an absolute http or https address, like the backend
 * demands for embedded pages and links.
 */
export function grueneIsValidUrl(url: string | null | undefined): boolean {
    if (!url) {
        return false;
    }
    const value = url.trim();
    const hasSpaceOrControl = Array.from(value).some(char => char.charCodeAt(0) < 32 || /\s/.test(char));
    if (!value || value.length > GRUENE_MAX_URL_LENGTH || hasSpaceOrControl) {
        return false;
    }
    try {
        const parsed = new URL(value);
        return (parsed.protocol === `http:` || parsed.protocol === `https:`) && !!parsed.host;
    } catch {
        return false;
    }
}

/**
 * Tells if an embedded page comes from another origin than OpenSlides. Only
 * then the iframe may keep its own origin (allow-same-origin): a page of the
 * own origin could otherwise lift its sandbox and act as the participant.
 * Everything that cannot be parsed counts as the own origin.
 */
export function grueneIsForeignOrigin(url: string, ownOrigin: string): boolean {
    try {
        const parsed = new URL(url.trim(), ownOrigin);
        if (parsed.protocol !== `http:` && parsed.protocol !== `https:`) {
            return false;
        }
        return parsed.origin !== new URL(ownOrigin).origin;
    } catch {
        return false;
    }
}

export type GrueneFileKind = `image` | `video` | `audio` | `pdf` | `file`;

/**
 * How a file is shown on a page.
 */
export function grueneFileKind(mimetype: string | null | undefined): GrueneFileKind {
    const type = (mimetype ?? ``).toLowerCase();
    if (type.startsWith(`image/`)) {
        return `image`;
    }
    if (type.startsWith(`video/`)) {
        return `video`;
    }
    if (type.startsWith(`audio/`)) {
        return `audio`;
    }
    if (type === `application/pdf`) {
        return `pdf`;
    }
    return `file`;
}

export interface GrueneSrcdocStyle {
    color?: string;
    fontFamily?: string;
}

/**
 * Builds the document of an HTML block. The code runs in an iframe without
 * allow-same-origin. A small script reports the height of the content to the
 * page (GRUENE_FRAME_HEIGHT_MESSAGE), links open in a new tab.
 */
export function grueneBuildHtmlSrcdoc(code: string, frameId: string, style: GrueneSrcdocStyle = {}): string {
    const cssValue = (value: string | undefined): string => (value ?? ``).replace(/[<>{};]/g, ``).trim();
    const color = cssValue(style.color);
    const fontFamily = cssValue(style.fontFamily);
    const bodyStyle = [`margin:0`, color ? `color:${color}` : ``, fontFamily ? `font-family:${fontFamily}` : ``]
        .filter(rule => !!rule)
        .join(`;`);
    const scriptValue = (value: string): string => JSON.stringify(value).replace(/</g, `\\u003c`);
    const script =
        `(function(){var id=${scriptValue(frameId)};var type=${scriptValue(GRUENE_FRAME_HEIGHT_MESSAGE)};` +
        `function send(){var h=Math.ceil(document.documentElement.getBoundingClientRect().height);` +
        `parent.postMessage({type:type,id:id,height:h},'*');}` +
        `window.addEventListener('load',send);` +
        `if(window.ResizeObserver){new ResizeObserver(send).observe(document.documentElement);}` +
        `setTimeout(send,0);})();`;
    const head = /^\s*<!doctype/i.test(code)
        ? ``
        : `<!DOCTYPE html><meta charset="utf-8"><base target="_blank"><style>body{${bodyStyle}}</style>`;
    return `${head}${code}\n<script>${script}</script>`;
}

export interface GrueneDraftGalleryItem {
    meeting_mediafile_id: Id | null;
    caption?: string;
    url?: string;
}

/**
 * Blocks while they are edited: files may still be missing, heights may be
 * empty.
 */
export type GrueneDraftBlock =
    | GrueneTextBlock
    | { type: `media`; meeting_mediafile_id: Id | null; caption?: string }
    | { type: `gallery`; size: GrueneGallerySize; items: GrueneDraftGalleryItem[] }
    | (Omit<GrueneHtmlBlock, `height`> & { height?: number | string | null })
    | (Omit<GrueneIframeBlock, `height`> & { height?: number | string | null });

export function grueneNewBlock(type: GrueneCustomPageBlockType): GrueneDraftBlock {
    switch (type) {
        case `text`:
            return { type, text: `` };
        case `media`:
            return { type, meeting_mediafile_id: null, caption: `` };
        case `gallery`:
            return { type, size: `medium`, items: [] };
        case `html`:
            return { type, code: ``, height: null };
        case `iframe`:
            return { type, url: ``, title: ``, height: GRUENE_DEFAULT_IFRAME_HEIGHT };
    }
}

/**
 * Copies stored blocks for editing.
 */
export function grueneDraftBlocks(blocks: GrueneCustomPageBlock[] | null | undefined): GrueneDraftBlock[] {
    return (blocks ?? []).map(block => {
        if (block.type === `gallery`) {
            return { ...block, items: (block.items ?? []).map(item => ({ ...item })) };
        }
        return { ...block };
    });
}

export interface GrueneBlockProblem {
    /**
     * English message with placeholders, as the backend sends it.
     */
    message: string;
    params: Record<string, number | string>;
}

function emptyHeight(height: number | string | null | undefined): boolean {
    return height === null || height === undefined || (typeof height === `string` && height.trim() === ``);
}

function heightProblem(height: number | string | null | undefined, number: number): GrueneBlockProblem | null {
    if (emptyHeight(height)) {
        return null;
    }
    const value = Number(height);
    if (!Number.isInteger(value) || value < GRUENE_MIN_HEIGHT || value > GRUENE_MAX_HEIGHT) {
        return {
            message: `The height in block {{number}} must be between {{min}} and {{max}} pixels.`,
            params: { number, min: GRUENE_MIN_HEIGHT, max: GRUENE_MAX_HEIGHT }
        };
    }
    return null;
}

/**
 * Finds the first problem of the blocks that the backend would reject.
 */
export function grueneFindBlockProblem(blocks: GrueneDraftBlock[]): GrueneBlockProblem | null {
    if (blocks.length > GRUENE_MAX_BLOCKS) {
        return { message: `A page can have at most {{max}} blocks.`, params: { max: GRUENE_MAX_BLOCKS } };
    }
    for (const [index, block] of blocks.entries()) {
        const number = index + 1;
        const needsFile = { message: `Block {{number}} needs a file.`, params: { number } };
        const badUrl = {
            message: `The address in block {{number}} must start with http:// or https://.`,
            params: { number }
        };
        switch (block.type) {
            case `media`:
                if (!block.meeting_mediafile_id) {
                    return needsFile;
                }
                break;
            case `gallery`:
                if (block.items.length > GRUENE_MAX_GALLERY_ITEMS) {
                    return {
                        message: `Block {{number}} can have at most {{max}} pictures.`,
                        params: { number, max: GRUENE_MAX_GALLERY_ITEMS }
                    };
                }
                for (const item of block.items) {
                    if (!item.meeting_mediafile_id) {
                        return needsFile;
                    }
                    if (item.url?.trim() && !grueneIsValidUrl(item.url)) {
                        return badUrl;
                    }
                }
                break;
            case `html`: {
                const problem = heightProblem(block.height, number);
                if (problem) {
                    return problem;
                }
                break;
            }
            case `iframe`: {
                if (!block.url?.trim()) {
                    return { message: `Block {{number}} needs an address.`, params: { number } };
                }
                if (!grueneIsValidUrl(block.url)) {
                    return badUrl;
                }
                const problem = heightProblem(block.height, number);
                if (problem) {
                    return problem;
                }
                break;
            }
        }
    }
    return null;
}

/**
 * Turns edited blocks into the content the backend expects: trims texts and
 * leaves out empty optional values. Call grueneFindBlockProblem first.
 */
export function grueneCleanBlocks(blocks: GrueneDraftBlock[]): GrueneCustomPageBlock[] {
    const optional = (value: string | undefined): string | undefined => value?.trim() || undefined;
    const height = (value: number | string | null | undefined): number | undefined =>
        emptyHeight(value) ? undefined : Number(value);
    const withoutUndefined = <T extends object>(value: T): T =>
        Object.fromEntries(Object.entries(value).filter(([, entry]) => entry !== undefined)) as T;
    return blocks.map(block => {
        switch (block.type) {
            case `text`:
                return { type: block.type, text: block.text ?? `` };
            case `media`:
                return withoutUndefined({
                    type: block.type,
                    meeting_mediafile_id: block.meeting_mediafile_id!,
                    caption: optional(block.caption)
                });
            case `gallery`:
                return {
                    type: block.type,
                    size: block.size,
                    items: block.items.map(item =>
                        withoutUndefined({
                            meeting_mediafile_id: item.meeting_mediafile_id!,
                            caption: optional(item.caption),
                            url: optional(item.url)
                        })
                    )
                };
            case `html`:
                return withoutUndefined({ type: block.type, code: block.code ?? ``, height: height(block.height) });
            case `iframe`:
                return withoutUndefined({
                    type: block.type,
                    url: block.url.trim(),
                    height: height(block.height),
                    title: optional(block.title)
                });
        }
    });
}

/**
 * Moves an entry of a list, returns a new list.
 */
export function grueneMove<T>(list: T[], from: number, to: number): T[] {
    if (from < 0 || from >= list.length || to < 0 || to >= list.length || from === to) {
        return list;
    }
    const result = [...list];
    const [entry] = result.splice(from, 1);
    result.splice(to, 0, entry);
    return result;
}

/** Ä3 (Weiterentwicklungen II): The arrow that marks links to other websites. */
export const GRUENE_EXTERNAL_LINK_MARK = `↗`;

/**
 * Ä3: The address of a page that is a link, or null. Only absolute http and
 * https addresses count, like the backend demands.
 */
export function grueneExternalUrl(page: { external_url?: string | null } | null | undefined): string | null {
    const url = page?.external_url?.trim();
    return url && grueneIsValidUrl(url) ? url : null;
}

/** Ä3: The host of an address for display, e.g. "antraege.gruene.de", or the address itself. */
export function grueneUrlHost(url: string | null | undefined): string {
    if (!url) {
        return ``;
    }
    try {
        return new URL(url).host || url;
    } catch {
        return url;
    }
}
