import { inject, Service } from '@angular/core';
import { GrueneAssignmentBlockRepositoryService } from '@app/gateways/repositories/gruene-assignment-blocks/gruene-assignment-block-repository.service'; // GRUENE
import { BaseFilterListService, OsFilter, OsFilterOption } from '@app/site/base/base-filter.service';
import { ActiveFiltersService } from '@app/site/services/active-filters.service';
import { _ } from '@ngx-translate/core'; // GRUENE: Wahlblöcke

import { AssignmentPhases } from '../../../definitions';
import { ViewAssignment } from '../../../view-models/view-assignment';

/**
 * Filter service for the assignment list
 */
@Service()
export class AssignmentFilterListService extends BaseFilterListService<ViewAssignment> {
    /**
     * set the storage key name
     */
    protected storageKey = `AssignmentList`;

    // GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
    private grueneBlockFilterOptions: OsFilter<ViewAssignment> = {
        property: `gruene_assignment_block_id`,
        label: _(`Election block`),
        options: []
    };

    public constructor() {
        const store = inject(ActiveFiltersService);
        super(store);
        // GRUENE: Wahlblöcke
        this.updateFilterForRepo({
            repo: inject(GrueneAssignmentBlockRepositoryService),
            filter: this.grueneBlockFilterOptions,
            noneOptionLabel: _(`No election block`)
        });
    }

    /**
     * @returns the filter definition
     */
    protected getFilterDefinitions(): OsFilter<ViewAssignment>[] {
        return [
            {
                label: `Phase`,
                property: `phase`,
                options: this.createPhaseOptions()
            },
            this.grueneBlockFilterOptions // GRUENE: Wahlblöcke
        ];
    }

    /**
     * Creates options for assignment phases
     */
    private createPhaseOptions(): OsFilterOption[] {
        return AssignmentPhases.map(ap => ({ label: ap.display_name, condition: ap.value, isActive: false }));
    }
}
