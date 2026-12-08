// GRUENE: KI-Schnittstelle (Wunsch 13)
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MatTooltipModule } from '@angular/material/tooltip';
import { _, TranslatePipe, TranslateService } from '@ngx-translate/core';

import {
    grueneAiClaudeCodeCommand,
    grueneAiCopyToClipboard,
    grueneAiHttpConfig,
    grueneAiMcpRemoteConfig
} from '../../gruene-ai-logic';

export interface GrueneAiKeyDialogData {
    name: string;
    key: string;
    endpoint: string;
}

interface Snippet {
    title: string;
    hint: string;
    text: string;
}

/**
 * Shows a new key once, with lines for the configuration of AI programs.
 * OpenSlides cannot show the key again.
 */
@Component({
    selector: `os-gruene-ai-key-dialog`,
    templateUrl: `./gruene-ai-key-dialog.component.html`,
    styleUrls: [`./gruene-ai-key-dialog.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [MatButtonModule, MatDialogModule, MatIconModule, MatTooltipModule, TranslatePipe]
})
export class GrueneAiKeyDialogComponent {
    public readonly data = inject<GrueneAiKeyDialogData>(MAT_DIALOG_DATA);

    public readonly snippets: Snippet[] = [
        {
            title: `Claude Code`,
            hint: _(`Run this command in a terminal.`),
            text: grueneAiClaudeCodeCommand(this.data.endpoint, this.data.key)
        },
        {
            title: _(`Programs which connect over HTTP`),
            hint: _(`For example the file .mcp.json of Claude Code or the MCP settings of Cursor.`),
            text: grueneAiHttpConfig(this.data.endpoint, this.data.key)
        },
        {
            title: `Claude Desktop`,
            hint: _(`In the file claude_desktop_config.json. Needs Node.js.`),
            text: grueneAiMcpRemoteConfig(this.data.endpoint, this.data.key)
        }
    ];

    private snackBar = inject(MatSnackBar);
    private translate = inject(TranslateService);

    public async copy(text: string): Promise<void> {
        try {
            await grueneAiCopyToClipboard(text);
            this.snackBar.open(this.translate.instant(`Copied to clipboard.`), undefined, { duration: 2000 });
        } catch {
            this.snackBar.open(this.translate.instant(`Could not copy. Please select the text and copy it.`), `OK`);
        }
    }
}
