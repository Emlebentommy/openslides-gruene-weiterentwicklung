// GRUENE: KI-Schnittstelle (Wunsch 13)
import {
    grueneAiBase64Url,
    grueneAiClaudeCodeCommand,
    grueneAiCreateKey,
    grueneAiDateString,
    grueneAiDateToTimestamp,
    grueneAiDefaultExpiryDate,
    grueneAiEndpoint,
    grueneAiHttpConfig,
    grueneAiIsExpired,
    grueneAiIsPastDate,
    grueneAiKeyHash,
    grueneAiKeyHint,
    grueneAiMcpRemoteConfig,
    grueneAiTimestampToDate
} from './gruene-ai-logic';

const KEY = `osmcp_` + `a`.repeat(43);
const ENDPOINT = `https://openslides.example/system/mcp`;

describe(`gruene ai logic`, () => {
    it(`creates keys with prefix and 32 random bytes in base64url`, () => {
        const key = grueneAiCreateKey();
        expect(key).toMatch(/^osmcp_[A-Za-z0-9_-]{43}$/);
        expect(grueneAiCreateKey()).not.toEqual(key);
    });

    it(`uses the given random bytes`, () => {
        const key = grueneAiCreateKey(bytes => bytes.fill(255));
        expect(key).toEqual(`osmcp_` + `_`.repeat(42) + `8`);
    });

    it(`encodes base64url without padding`, () => {
        expect(grueneAiBase64Url(new Uint8Array([251, 255]))).toEqual(`-_8`);
        expect(grueneAiBase64Url(new Uint8Array([]))).toEqual(``);
    });

    it(`hashes keys like the server (SHA-256, hex)`, async () => {
        expect(await grueneAiKeyHash(`abc`)).toEqual(
            `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`
        );
        expect(await grueneAiKeyHash(KEY)).toMatch(/^[0-9a-f]{64}$/);
    });

    it(`needs a secure connection for hashing`, async () => {
        await expectAsync(grueneAiKeyHash(KEY, null)).toBeRejectedWithError(/secure connection/);
    });

    it(`shows the last four characters as hint`, () => {
        expect(grueneAiKeyHint(`osmcp_abcdXyZ_`)).toEqual(`XyZ_`);
        expect(grueneAiKeyHint(KEY)).toMatch(/^[A-Za-z0-9_-]{1,8}$/);
    });

    it(`builds the endpoint`, () => {
        expect(grueneAiEndpoint(`https://openslides.example`)).toEqual(ENDPOINT);
        expect(grueneAiEndpoint(`https://openslides.example/`)).toEqual(ENDPOINT);
    });

    it(`builds the configuration lines`, () => {
        expect(grueneAiClaudeCodeCommand(ENDPOINT, KEY)).toEqual(
            `claude mcp add --transport http openslides ${ENDPOINT} --header "Authorization: Bearer ${KEY}"`
        );
        expect(JSON.parse(grueneAiHttpConfig(ENDPOINT, KEY))).toEqual({
            mcpServers: {
                openslides: { type: `http`, url: ENDPOINT, headers: { Authorization: `Bearer ${KEY}` } }
            }
        });
        expect(JSON.parse(grueneAiMcpRemoteConfig(ENDPOINT, KEY))).toEqual({
            mcpServers: {
                openslides: {
                    command: `npx`,
                    args: [`-y`, `mcp-remote`, ENDPOINT, `--header`, `Authorization:\${OPENSLIDES_KEY}`],
                    env: { OPENSLIDES_KEY: `Bearer ${KEY}` }
                }
            }
        });
    });

    it(`proposes an expiry date in 90 days`, () => {
        expect(grueneAiDefaultExpiryDate(new Date(2026, 11, 8, 15, 30))).toEqual(`2027-03-08`);
    });

    it(`converts dates to the end of the day and back`, () => {
        const timestamp = grueneAiDateToTimestamp(`2027-03-08`)!;
        expect(new Date(timestamp * 1000)).toEqual(new Date(2027, 2, 8, 23, 59, 59));
        expect(grueneAiTimestampToDate(timestamp)).toEqual(`2027-03-08`);
        expect(grueneAiDateToTimestamp(``)).toBeNull();
        expect(grueneAiDateToTimestamp(null)).toBeNull();
        expect(grueneAiDateToTimestamp(`8.3.2027`)).toBeNull();
        expect(grueneAiTimestampToDate(null)).toEqual(``);
        expect(grueneAiDateString(new Date(2027, 0, 5))).toEqual(`2027-01-05`);
    });

    it(`knows past dates and expired keys`, () => {
        const now = new Date(2026, 11, 8, 12, 0);
        expect(grueneAiIsPastDate(`2026-12-07`, now)).toBeTrue();
        expect(grueneAiIsPastDate(`2026-12-08`, now)).toBeFalse();
        expect(grueneAiIsPastDate(``, now)).toBeFalse();
        expect(grueneAiIsExpired(now.getTime() / 1000 - 1, now)).toBeTrue();
        expect(grueneAiIsExpired(now.getTime() / 1000 + 60, now)).toBeFalse();
        expect(grueneAiIsExpired(null, now)).toBeFalse();
    });
});
