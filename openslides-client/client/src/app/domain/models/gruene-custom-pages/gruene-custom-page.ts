// GRUENE: Eigene Seiten (Wunsch 5)
import { Id } from '../../definitions/key-types';
import { HasMeetingId } from '../../interfaces/has-meeting-id';
import { BaseModel } from '../base/base-model';

export type GrueneGallerySize = `small` | `medium` | `large`;

export interface GrueneTextBlock {
    type: `text`;
    text: string;
}

export interface GrueneMediaBlock {
    type: `media`;
    meeting_mediafile_id: Id;
    caption?: string;
}

export interface GrueneGalleryItem {
    meeting_mediafile_id: Id;
    caption?: string;
    url?: string;
}

export interface GrueneGalleryBlock {
    type: `gallery`;
    size: GrueneGallerySize;
    items: GrueneGalleryItem[];
}

/**
 * Own code. The client shows it in a sandboxed iframe without
 * allow-same-origin, so it cannot reach the login of the participants.
 * Without height the iframe takes the height of its content.
 */
export interface GrueneHtmlBlock {
    type: `html`;
    code: string;
    height?: number;
}

export interface GrueneIframeBlock {
    type: `iframe`;
    url: string;
    height?: number;
    title?: string;
}

export type GrueneCustomPageBlock =
    GrueneTextBlock | GrueneMediaBlock | GrueneGalleryBlock | GrueneHtmlBlock | GrueneIframeBlock;

export type GrueneCustomPageBlockType = GrueneCustomPageBlock[`type`];

/**
 * A page of a meeting with its own entry in the menu. The backend checks the
 * blocks (action/actions/gruene_custom_page/content.py) and sets
 * meeting_mediafile_ids from them.
 */
export class GrueneCustomPage extends BaseModel<GrueneCustomPage> {
    public static readonly COLLECTION = `gruene_custom_page`;

    public readonly title!: string;
    public readonly icon!: string | null;
    public readonly weight!: number;
    public readonly published!: boolean;
    public readonly content!: GrueneCustomPageBlock[] | null;
    /** Ä3 (Weiterentwicklungen II): If set, the page is a link to this address. */
    public readonly external_url!: string | null;

    public readonly group_ids!: Id[]; // (group/gruene_custom_page_ids)[];
    public readonly meeting_mediafile_ids!: Id[]; // (meeting_mediafile/gruene_custom_page_ids)[];

    public constructor(input?: Partial<GrueneCustomPage>) {
        super(GrueneCustomPage.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof GrueneCustomPage)[] = [
        `id`,
        `title`,
        `icon`,
        `weight`,
        `published`,
        `content`,
        `external_url`,
        `group_ids`,
        `meeting_mediafile_ids`,
        `meeting_id`
    ];
}
export interface GrueneCustomPage extends HasMeetingId {}
