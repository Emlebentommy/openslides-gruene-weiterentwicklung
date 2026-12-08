// GRUENE: KI-Schnittstelle (Wunsch 13)
//
// Keys, configuration lines and dates of the AI interface, without Angular,
// so that the unit tests can check them directly.

export const GRUENE_AI_KEY_PREFIX = `osmcp_`;
export const GRUENE_AI_MCP_PATH = `/system/mcp`;
/** Proposed validity of a new AI access. */
export const GRUENE_AI_DEFAULT_DAYS = 90;
/** Name of the MCP server in the configuration of the AI programs. */
export const GRUENE_AI_SERVER_NAME = `openslides`;

const KEY_BYTES = 32;
const HINT_LENGTH = 4;

export function grueneAiBase64Url(bytes: Uint8Array): string {
    let binary = ``;
    bytes.forEach(byte => (binary += String.fromCharCode(byte)));
    return btoa(binary).replace(/\+/g, `-`).replace(/\//g, `_`).replace(/=+$/, ``);
}

/** A new secret key: the prefix and 32 random bytes in base64url (49 characters). */
export function grueneAiCreateKey(
    fillRandom: (bytes: Uint8Array<ArrayBuffer>) => Uint8Array<ArrayBuffer> = bytes => crypto.getRandomValues(bytes)
): string {
    return GRUENE_AI_KEY_PREFIX + grueneAiBase64Url(fillRandom(new Uint8Array(KEY_BYTES)));
}

/**
 * The SHA-256 hash of the key in hex, as the server computes it. Browsers
 * offer crypto.subtle only on secure connections (HTTPS or localhost).
 */
export async function grueneAiKeyHash(
    key: string,
    subtle: SubtleCrypto | null = globalThis.crypto?.subtle ?? null
): Promise<string> {
    if (!subtle) {
        throw new Error(`Keys can only be created on a secure connection (HTTPS).`);
    }
    const digest = await subtle.digest(`SHA-256`, new TextEncoder().encode(key));
    return Array.from(new Uint8Array(digest))
        .map(byte => byte.toString(16).padStart(2, `0`))
        .join(``);
}

/** The last characters of the key. They help to recognize it later. */
export function grueneAiKeyHint(key: string): string {
    return key.slice(-HINT_LENGTH);
}

export function grueneAiEndpoint(origin: string): string {
    return origin.replace(/\/+$/, ``) + GRUENE_AI_MCP_PATH;
}

/** Command for Claude Code. */
export function grueneAiClaudeCodeCommand(endpoint: string, key: string): string {
    return (
        `claude mcp add --transport http ${GRUENE_AI_SERVER_NAME} ${endpoint} ` +
        `--header "Authorization: Bearer ${key}"`
    );
}

/** Configuration for programs which connect to MCP servers over HTTP themselves. */
export function grueneAiHttpConfig(endpoint: string, key: string): string {
    return JSON.stringify(
        {
            mcpServers: {
                [GRUENE_AI_SERVER_NAME]: {
                    type: `http`,
                    url: endpoint,
                    headers: { Authorization: `Bearer ${key}` }
                }
            }
        },
        null,
        2
    );
}

/**
 * Configuration for Claude Desktop and other programs which only start local
 * MCP servers. mcp-remote forwards to the endpoint. The header has no space
 * after the colon, because some systems split arguments at spaces.
 */
export function grueneAiMcpRemoteConfig(endpoint: string, key: string): string {
    return JSON.stringify(
        {
            mcpServers: {
                [GRUENE_AI_SERVER_NAME]: {
                    command: `npx`,
                    args: [`-y`, `mcp-remote`, endpoint, `--header`, `Authorization:\${OPENSLIDES_KEY}`],
                    env: { OPENSLIDES_KEY: `Bearer ${key}` }
                }
            }
        },
        null,
        2
    );
}

/** Copies text. The Clipboard API needs a secure connection, else a fallback is used. */
export async function grueneAiCopyToClipboard(text: string): Promise<void> {
    if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
        return;
    }
    const element = document.createElement(`textarea`);
    element.value = text;
    element.style.position = `fixed`;
    element.style.opacity = `0`;
    document.body.appendChild(element);
    element.select();
    const copied = document.execCommand(`copy`);
    document.body.removeChild(element);
    if (!copied) {
        throw new Error(`Copying failed.`);
    }
}

function pad(value: number): string {
    return String(value).padStart(2, `0`);
}

/** A local date as yyyy-mm-dd, the format of date inputs. */
export function grueneAiDateString(date: Date): string {
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** Proposed expiry date of a new AI access. */
export function grueneAiDefaultExpiryDate(now: Date = new Date()): string {
    const date = new Date(now.getFullYear(), now.getMonth(), now.getDate() + GRUENE_AI_DEFAULT_DAYS);
    return grueneAiDateString(date);
}

/** A key is valid until the end of the chosen day (local time). Empty: no expiry. */
export function grueneAiDateToTimestamp(date: string | null | undefined): number | null {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date ?? ``);
    if (!match) {
        return null;
    }
    const end = new Date(+match[1], +match[2] - 1, +match[3], 23, 59, 59);
    return Math.floor(end.getTime() / 1000);
}

export function grueneAiTimestampToDate(timestamp: number | null | undefined): string {
    return timestamp ? grueneAiDateString(new Date(timestamp * 1000)) : ``;
}

/** Whether a chosen date lies in the past. Today is allowed. */
export function grueneAiIsPastDate(date: string | null | undefined, now: Date = new Date()): boolean {
    const timestamp = grueneAiDateToTimestamp(date);
    return timestamp !== null && timestamp * 1000 <= now.getTime();
}

export function grueneAiIsExpired(expiresAt: number | null | undefined, now: Date = new Date()): boolean {
    return !!expiresAt && expiresAt * 1000 <= now.getTime();
}

interface GrueneAiSettings {
    name: string;
    read_only: boolean;
    expires_at: number | null;
}

/** Only the changed settings, so that an unchanged past date is not sent again. */
export function grueneAiChangedSettings(
    old: Partial<GrueneAiSettings>,
    settings: GrueneAiSettings
): Partial<GrueneAiSettings> {
    const changes: Partial<GrueneAiSettings> = {};
    if (settings.name !== old.name) {
        changes.name = settings.name;
    }
    if (settings.read_only !== !!old.read_only) {
        changes.read_only = settings.read_only;
    }
    if (settings.expires_at !== (old.expires_at ?? null)) {
        changes.expires_at = settings.expires_at;
    }
    return changes;
}
