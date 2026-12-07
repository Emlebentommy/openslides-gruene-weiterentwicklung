// GRUENE: Bewerbungen direkt in OpenSlides (Wunsch 1)
import { _ } from '@ngx-translate/core';

export type GrueneApplicationFieldType = `text` | `markup` | `image` | `pdf`;

/**
 * A field of an application, configured in meeting/gruene_application_fields.
 * Private fields can only be seen by election managers and the candidate.
 */
export interface GrueneApplicationField {
    key: string;
    label: string;
    type: GrueneApplicationFieldType;
    required?: boolean;
    private?: boolean;
}

/**
 * The texts of an application by field key.
 */
export type GrueneApplicationValues = Record<string, string>;

export const GRUENE_APPLICATION_TEXT_TYPES: GrueneApplicationFieldType[] = [`text`, `markup`];
export const GRUENE_APPLICATION_FILE_TYPES: GrueneApplicationFieldType[] = [`image`, `pdf`];

export const GRUENE_APPLICATION_FIELD_TYPES: Record<GrueneApplicationFieldType, string> = {
    text: _(`Plain text`),
    markup: _(`Formatted text`),
    image: _(`Picture`),
    pdf: _(`PDF file`)
};

/**
 * The fields if the meeting has no own configuration. Same as
 * GRUENE_DEFAULT_APPLICATION_FIELDS in the backend; the labels are translated
 * in the client.
 */
export const GRUENE_DEFAULT_APPLICATION_FIELDS: GrueneApplicationField[] = [
    { key: `text`, label: _(`Application text`), type: `markup`, required: true, private: false },
    { key: `image`, label: _(`Picture`), type: `image`, required: false, private: false },
    { key: `vita`, label: _(`Political CV`), type: `markup`, required: false, private: false },
    { key: `votum`, label: _(`Endorsement`), type: `markup`, required: false, private: false },
    { key: `transparency`, label: _(`Transparency declaration`), type: `markup`, required: false, private: false },
    { key: `pdf`, label: _(`Application as PDF`), type: `pdf`, required: false, private: false }
];

/** Accepted file types and maximum sizes, as checked by the backend. */
export const GRUENE_APPLICATION_FILE_ACCEPT: Record<string, string> = {
    image: `image/jpeg,image/png,image/gif,image/webp,.jpg,.jpeg,.png,.gif,.webp`,
    pdf: `application/pdf,.pdf`
};
export const GRUENE_APPLICATION_MAX_FILE_SIZE: Record<string, number> = {
    image: 10 * 1024 * 1024,
    pdf: 20 * 1024 * 1024
};

/**
 * The configured fields of a meeting, or the default fields. Labels of the
 * default fields go through translate.
 */
export function grueneNormalizeFields(
    fields: GrueneApplicationField[] | null | undefined,
    translate: (label: string) => string
): GrueneApplicationField[] {
    if (!fields) {
        return GRUENE_DEFAULT_APPLICATION_FIELDS.map(field => ({ ...field, label: translate(field.label) }));
    }
    return fields
        .filter(field => !!field?.key)
        .map(field => ({ ...field, required: !!field.required, private: !!field.private }));
}

/**
 * True if a text of the given field type has no content. For formatted text,
 * an image counts as content.
 */
export function grueneIsEmptyText(value: string | null | undefined, type: string): boolean {
    if (!value) {
        return true;
    }
    if (!GRUENE_APPLICATION_TEXT_TYPES.includes(type as any) || type === `text`) {
        return !value.trim();
    }
    if (/<img\b/i.test(value)) {
        return false;
    }
    const text = value
        .replace(/<[^>]*>/g, ``)
        .replace(/&nbsp;|&#160;/g, ` `)
        .trim();
    return !text;
}
