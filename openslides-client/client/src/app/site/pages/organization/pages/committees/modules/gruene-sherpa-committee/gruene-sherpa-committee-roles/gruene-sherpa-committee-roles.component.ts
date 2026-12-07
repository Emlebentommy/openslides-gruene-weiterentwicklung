// GRUENE: Gremienadmins aus Sherpa-Rollen (Wunsch 6)
import {
    ChangeDetectionStrategy,
    ChangeDetectorRef,
    Component,
    EventEmitter,
    forwardRef,
    inject,
    Input,
    OnDestroy,
    OnInit,
    Output
} from '@angular/core';
import { ControlValueAccessor, NG_VALUE_ACCESSOR } from '@angular/forms';
import { MatAutocompleteModule, MatAutocompleteSelectedEvent } from '@angular/material/autocomplete';
import { MatChipsModule } from '@angular/material/chips';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Id } from '@app/domain/definitions/key-types';
import {
    GrueneSherpaCatalogEntry,
    GrueneSherpaCommitteePerson,
    GrueneSherpaCommitteePreview,
    GrueneSherpaPresenterService
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import {
    grueneEntryName,
    grueneIsUnknownKey,
    grueneSearchEntries
} from '@app/site/pages/meetings/pages/participants/pages/gruene-sherpa/gruene-sherpa-logic';
import { TranslatePipe } from '@ngx-translate/core';
import { catchError, debounceTime, distinctUntilChanged, from, of, Subject, Subscription, switchMap } from 'rxjs';

import {
    GRUENE_SHERPA_COMMITTEE_STATUS_LABELS,
    GRUENE_SHERPA_MAX_MANAGER_ROLES,
    GRUENE_SHERPA_MAX_SHOWN_PERSONS,
    grueneUniqueRoles
} from '../gruene-sherpa-committee-logic';

/**
 * Form field for committee/gruene_sherpa_manager_roles: roles of Sherpa whose
 * members become committee admins. Below the field it shows who becomes admin
 * with the chosen roles and who is no longer admin. Shows nothing if Sherpa is
 * not connected; availableChange tells the form.
 */
@Component({
    selector: `os-gruene-sherpa-committee-roles`,
    templateUrl: `./gruene-sherpa-committee-roles.component.html`,
    styleUrls: [`./gruene-sherpa-committee-roles.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    providers: [
        {
            provide: NG_VALUE_ACCESSOR,
            useExisting: forwardRef(() => GrueneSherpaCommitteeRolesComponent),
            multi: true
        }
    ],
    imports: [
        MatAutocompleteModule,
        MatChipsModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatTooltipModule,
        TranslatePipe
    ]
})
export class GrueneSherpaCommitteeRolesComponent implements ControlValueAccessor, OnInit, OnDestroy {
    /** The committee, or null for a new committee. */
    @Input()
    public committeeId: Id | null = null;

    @Output()
    public readonly availableChange = new EventEmitter<boolean>();

    public available = false;
    public disabled = false;
    public loading = false;
    public roles: string[] = [];
    public catalog: GrueneSherpaCatalogEntry[] = [];
    public preview: GrueneSherpaCommitteePreview | null = null;

    public readonly maxRoles = GRUENE_SHERPA_MAX_MANAGER_ROLES;

    private query = ``;
    private searchSignature = ``;
    private searchResultsCache: GrueneSherpaCatalogEntry[] = [];

    private readonly presenter = inject(GrueneSherpaPresenterService);
    private readonly cd = inject(ChangeDetectorRef);
    private readonly previewRequests = new Subject<string[]>();
    private subscription: Subscription | null = null;

    private onChange: (value: string[]) => void = () => {};
    private onTouched: () => void = () => {};

    public ngOnInit(): void {
        this.subscription = this.previewRequests
            .pipe(
                debounceTime(300),
                distinctUntilChanged((a, b) => JSON.stringify(a) === JSON.stringify(b)),
                switchMap(roles => {
                    this.loading = true;
                    this.cd.markForCheck();
                    return from(this.presenter.committee(this.committeeId, roles, !this.catalog.length)).pipe(
                        catchError(() => of({ available: false } as GrueneSherpaCommitteePreview))
                    );
                })
            )
            .subscribe(preview => {
                this.loading = false;
                if (preview.roles) {
                    this.catalog = preview.roles;
                }
                this.preview = preview.available ? preview : null;
                if (this.available !== preview.available) {
                    this.available = preview.available;
                    this.availableChange.emit(this.available);
                }
                this.cd.markForCheck();
            });
        this.previewRequests.next(this.roles);
    }

    public ngOnDestroy(): void {
        this.subscription?.unsubscribe();
    }

    public writeValue(value: string[] | null | undefined): void {
        this.roles = grueneUniqueRoles(value);
        this.previewRequests.next(this.roles);
        this.cd.markForCheck();
    }

    public registerOnChange(fn: (value: string[]) => void): void {
        this.onChange = fn;
    }

    public registerOnTouched(fn: () => void): void {
        this.onTouched = fn;
    }

    public setDisabledState(isDisabled: boolean): void {
        this.disabled = isDisabled;
        this.cd.markForCheck();
    }

    public setQuery(query: string): void {
        this.query = query ?? ``;
    }

    /** The search results. The same list comes back as long as nothing changed. */
    public searchResults(): GrueneSherpaCatalogEntry[] {
        const signature = [this.catalog.length, this.query, ...this.roles].join(`\u0000`);
        if (this.searchSignature !== signature) {
            this.searchSignature = signature;
            this.searchResultsCache = grueneSearchEntries(this.catalog, this.query, this.roles);
        }
        return this.searchResultsCache;
    }

    public addRole(event: MatAutocompleteSelectedEvent): void {
        const key = event.option.value as string;
        event.option.deselect();
        this.setQuery(``);
        if (key && !this.roles.includes(key) && this.roles.length < this.maxRoles) {
            this.setRoles([...this.roles, key]);
        }
    }

    public removeRole(key: string): void {
        this.setRoles(this.roles.filter(role => role !== key));
    }

    public roleName(key: string): string {
        return grueneEntryName(this.catalog, key);
    }

    /** Roles that Sherpa does not know (any more) stay visible with a warning. */
    public isUnknown(key: string): boolean {
        return !!this.catalog.length && grueneIsUnknownKey(this.catalog, key);
    }

    public statusLabel(person: GrueneSherpaCommitteePerson): string {
        return GRUENE_SHERPA_COMMITTEE_STATUS_LABELS[person.status];
    }

    public get shownPersons(): GrueneSherpaCommitteePerson[] {
        return (this.preview?.persons ?? []).slice(0, GRUENE_SHERPA_MAX_SHOWN_PERSONS);
    }

    public get hiddenPersons(): number {
        return Math.max(0, (this.preview?.persons?.length ?? 0) - GRUENE_SHERPA_MAX_SHOWN_PERSONS);
    }

    public get removedNames(): string {
        return (this.preview?.removed_persons ?? []).map(person => person.name).join(`, `);
    }

    private setRoles(roles: string[]): void {
        this.roles = roles;
        this.onChange(roles);
        this.onTouched();
        this.previewRequests.next(roles);
        this.cd.markForCheck();
    }
}
