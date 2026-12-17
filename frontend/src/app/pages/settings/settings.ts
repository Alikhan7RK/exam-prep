import { Component, OnInit, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { ApiService } from '../../core/api.service';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';

interface PasswordErrors {
  current_password?: string[];
  new_password?: string[];
}
import { Loading } from '../../shared/loading';

export const MAX_DAILY_GOAL = 500;

@Component({
  selector: 'app-settings',
  imports: [ReactiveFormsModule, Loading, ErrorMessage],
  templateUrl: './settings.html',
  styleUrl: './settings.css',
})
export class Settings implements OnInit {
  private readonly api = inject(ApiService);

  protected readonly maxGoal = MAX_DAILY_GOAL;
  protected readonly loading = signal(true);
  protected readonly loadError = signal('');

  protected readonly goalForm = new FormGroup({
    dailyGoal: new FormControl(20, {
      nonNullable: true,
      validators: [Validators.required, Validators.min(1), Validators.max(MAX_DAILY_GOAL)],
    }),
  });
  protected readonly savingGoal = signal(false);
  protected readonly goalError = signal('');
  protected readonly goalSaved = signal(false);

  protected readonly passwordForm = new FormGroup({
    current: new FormControl('', { nonNullable: true }),
    next: new FormControl('', { nonNullable: true }),
    confirm: new FormControl('', { nonNullable: true }),
  });
  protected readonly savingPassword = signal(false);
  protected readonly passwordErrors = signal<string[]>([]);
  protected readonly passwordChanged = signal(false);

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.loadError.set('');
    this.api.getSettings().subscribe({
      next: (settings) => {
        this.goalForm.setValue({ dailyGoal: settings.daily_goal });
        this.loading.set(false);
      },
      error: (err) => {
        this.loadError.set(httpErrorMessage(err, 'Could not load your settings.'));
        this.loading.set(false);
      },
    });
  }

  protected saveGoal(): void {
    this.goalSaved.set(false);
    const goal = this.goalForm.controls.dailyGoal;
    if (goal.invalid || !Number.isInteger(goal.value)) {
      this.goalError.set(`Choose a whole number of cards from 1 to ${MAX_DAILY_GOAL}.`);
      return;
    }
    this.savingGoal.set(true);
    this.goalError.set('');
    this.api.updateSettings({ daily_goal: goal.value }).subscribe({
      next: (settings) => {
        this.goalForm.setValue({ dailyGoal: settings.daily_goal });
        this.savingGoal.set(false);
        this.goalSaved.set(true);
      },
      error: (err) => {
        this.savingGoal.set(false);
        this.goalError.set(
          err.error?.daily_goal?.[0] ?? httpErrorMessage(err, 'Could not save your goal.'),
        );
      },
    });
  }

  protected changePassword(): void {
    this.passwordChanged.set(false);
    const { current, next, confirm } = this.passwordForm.getRawValue();
    if (!current || !next) {
      this.passwordErrors.set(['Enter your current password and a new one.']);
      return;
    }
    if (next !== confirm) {
      this.passwordErrors.set(['The new passwords do not match.']);
      return;
    }
    this.savingPassword.set(true);
    this.passwordErrors.set([]);
    this.api.changePassword(current, next).subscribe({
      next: () => {
        this.savingPassword.set(false);
        this.passwordChanged.set(true);
        this.passwordForm.reset();
      },
      error: (err) => {
        this.savingPassword.set(false);
        const body = (err.error ?? {}) as PasswordErrors;
        const messages = [...(body.current_password ?? []), ...(body.new_password ?? [])];
        this.passwordErrors.set(
          messages.length
            ? messages
            : [httpErrorMessage(err, 'Could not change your password. Please try again.')],
        );
      },
    });
  }
}
