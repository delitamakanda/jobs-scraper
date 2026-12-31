import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { vi } from 'vitest';
import { ApplicationStore } from '../../core/state/application.store';
import { makeApplication } from '../../shared/testing/application.fixture';
import { ApplicationsPage } from './applications.page';
import { DialogsService } from './services/dialogs.service';

describe('ApplicationsPage', () => {
  const applications = signal([
    makeApplication({ id: 1, status: 'SAVED' }),
    makeApplication({ id: 2, status: 'APPLIED' }),
  ]);
  const store = {
    applications,
    fetchApplications: vi.fn(),
    updateApplicationStatus: vi.fn(),
  };

  async function setup() {
    TestBed.configureTestingModule({
      imports: [ApplicationsPage],
      providers: [{ provide: DialogsService, useValue: {} }],
    });
    // The page re-provides ApplicationStore at component level: override it with a double.
    TestBed.overrideComponent(ApplicationsPage, {
      set: { providers: [{ provide: ApplicationStore, useValue: store }] },
    });
    const fixture = TestBed.createComponent(ApplicationsPage);
    await fixture.whenStable();
    return fixture;
  }

  function changeStatus(fixture: { nativeElement: unknown }, id: number, value: string) {
    const select = (fixture.nativeElement as HTMLElement).querySelector(
      `select#status-${id}`,
    ) as HTMLSelectElement;
    select.value = value;
    select.dispatchEvent(new Event('change'));
  }

  beforeEach(() => {
    vi.resetAllMocks();
    vi.spyOn(console, 'log').mockImplementation(() => undefined);
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
  });

  afterEach(() => vi.restoreAllMocks());

  it('fetches applications on init and feeds the kanban', async () => {
    const fixture = await setup();

    expect(store.fetchApplications).toHaveBeenCalledTimes(1);
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('select#status-1')).toBeTruthy();
    expect(el.querySelector('select#status-2')).toBeTruthy();
  });

  it('calls updateApplicationStatus when a card status changes', async () => {
    store.updateApplicationStatus.mockReturnValue(of(makeApplication({ id: 1, status: 'OFFER' })));
    const fixture = await setup();

    changeStatus(fixture, 1, 'OFFER');

    expect(store.updateApplicationStatus).toHaveBeenCalledWith(1, 'OFFER');
  });

  it('handles an API error on status change without throwing', async () => {
    store.updateApplicationStatus.mockReturnValue(throwError(() => new Error('500')));
    const fixture = await setup();

    expect(() => changeStatus(fixture, 1, 'OFFER')).not.toThrow();
    expect(console.error).toHaveBeenCalled();
  });
});
