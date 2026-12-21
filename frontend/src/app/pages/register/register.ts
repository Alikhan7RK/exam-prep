import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { httpErrorMessage } from '../../shared/http-error';
import { returnUrl } from '../../shared/return-url';

type FieldErrors = Partial<Record<'username' | 'email' | 'password', string[]>>;

@Component({
  selector: 'app-register',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './register.html',
  styleUrl: '../../shared/auth-form.css',
})
export class Register {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  protected readonly form = new FormGroup({
    username: new FormControl('', { nonNullable: true }),
    email: new FormControl('', { nonNullable: true }),
    password: new FormControl('', { nonNullable: true }),
    confirm: new FormControl('', { nonNullable: true }),
  });
  protected readonly loading = signal(false);
  protected readonly error = signal('');
  protected readonly fieldErrors = signal<FieldErrors>({});

  protected submit(): void {
    this.error.set('');
    this.fieldErrors.set({});
    const { username, email, password, confirm } = this.form.getRawValue();
    if (!username || !password) {
      this.error.set($localize`Username and password are required.`);
      return;
    }
    if (password !== confirm) {
      this.fieldErrors.set({ password: [$localize`Passwords do not match.`] });
      return;
    }
    this.loading.set(true);
    this.auth.register({ username, email: email || undefined, password }).subscribe({
      next: () => this.router.navigateByUrl(returnUrl(this.route)),
      error: (err: HttpErrorResponse) => {
        this.loading.set(false);
        if (err.status === 400 && err.error && typeof err.error === 'object') {
          this.fieldErrors.set(err.error);
        } else {
          this.error.set(
            httpErrorMessage(err, $localize`Could not create the account. Please try again.`),
          );
        }
      },
    });
  }
}
