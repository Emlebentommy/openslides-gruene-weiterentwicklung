// GRUENE: KI-Schnittstelle (Wunsch 13)
import { Id } from '../../definitions/key-types';
import { BaseModel } from '../base/base-model';

/**
 * An AI access: an AI program works over MCP (endpoint /system/mcp) with the
 * rights of a superadmin. The browser creates the secret key. The server only
 * stores its SHA-256 hash, which nobody can read.
 */
export class GrueneAiAccess extends BaseModel<GrueneAiAccess> {
    public static readonly COLLECTION = `gruene_ai_access`;

    public readonly name!: string;
    /** The superadmin whose rights the AI uses. Not a relation. */
    public readonly user_id!: Id;
    /** The last characters of the key. */
    public readonly token_hint!: string | null;
    public readonly read_only!: boolean;
    /** Unix seconds. Empty means no expiry. */
    public readonly expires_at!: number | null;
    public readonly created_at!: number | null;
    public readonly last_used_at!: number | null;
    public readonly organization_id!: Id; // organization/gruene_ai_access_ids

    public constructor(input?: Partial<GrueneAiAccess>) {
        super(GrueneAiAccess.COLLECTION, input);
    }

    public static readonly REQUESTABLE_FIELDS: (keyof GrueneAiAccess)[] = [
        `id`,
        `name`,
        `user_id`,
        `token_hint`,
        `read_only`,
        `expires_at`,
        `created_at`,
        `last_used_at`,
        `organization_id`
    ];
}
