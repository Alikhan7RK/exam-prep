import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { AuthService } from '../../core/auth.service';
import { Language, LANGUAGES, activeLanguage } from '../../core/i18n';
import { InstallPrompt } from '../../core/install-prompt';
import { LanguageSync } from '../../core/language-sync';
import { ThemeService } from '../../core/theme.service';
import { Icon } from '../../shared/icon';

@Component({
  selector: 'app-navbar',
  imports: [RouterLink, RouterLinkActive, Icon],
  template: `
    <nav class="navbar" aria-label="Main" i18n-aria-label [class.crowded]="!auth.isLoggedIn()">
      <a [routerLink]="auth.isLoggedIn() ? '/decks' : '/'" class="brand">
        <svg class="mark" viewBox="0 0 64 64" aria-hidden="true">
          <rect width="64" height="64" rx="14" class="mark-bg" />
          <rect
            x="17"
            y="13"
            width="34"
            height="26"
            rx="4"
            class="mark-back"
            transform="rotate(-8 34 26)"
          />
          <rect x="13" y="22" width="38" height="29" rx="4" class="mark-card" />
          <path d="M20 36.5h24" class="mark-swipe" />
        </svg>
        <span class="wordmark">exam-prep</span>
      </a>
      @if (auth.isLoggedIn()) {
        <div class="sections">
          <a
            routerLink="/decks"
            routerLinkActive="active"
            [routerLinkActiveOptions]="{ exact: true }"
            i18n
            >Decks</a
          >
          <a routerLink="/dashboard" routerLinkActive="active" i18n>Dashboard</a>
          <a routerLink="/decks/new" routerLinkActive="active" i18n>New deck</a>
          <a routerLink="/settings" routerLinkActive="active" i18n>Settings</a>
        </div>
        <div class="account">
          <span class="user">{{ auth.username() }}</span>
          <button type="button" class="link logout" (click)="auth.logout()">
            <app-icon name="logout" [size]="18" />
            <span class="logout-text" i18n>Log out</span>
          </button>
        </div>
      } @else {
        <div class="account">
          <a routerLink="/login" routerLinkActive="active" i18n>Log in</a>
          <a routerLink="/register" class="button register" i18n>Register</a>
        </div>
      }
      @if (installer.available()) {
        <button type="button" class="secondary install" (click)="installer.install()">
          <app-icon name="download" [size]="18" />
          <span class="install-text" i18n>Install app</span>
        </button>
      }
      <label class="language">
        <span class="visually-hidden" i18n>Language</span>
        <select (change)="changeLanguage($any($event.target).value)" title="Language" i18n-title>
          @for (option of languages; track option.code) {
            <option
              [value]="option.code"
              [selected]="option.code === language"
              [attr.lang]="option.code"
              [title]="option.name"
            >
              {{ option.short }}
            </option>
          }
        </select>
      </label>
      <button
        type="button"
        class="link theme-toggle"
        [attr.aria-label]="theme.theme() === 'dark' ? text.toLight : text.toDark"
        [attr.aria-pressed]="theme.theme() === 'dark'"
        [title]="theme.theme() === 'dark' ? text.light : text.dark"
        (click)="theme.toggle()"
      >
        <app-icon [name]="theme.theme() === 'dark' ? 'sun' : 'moon'" />
      </button>
    </nav>
  `,
  styles: `
    .navbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: var(--space-2) var(--space-5);
      max-width: 960px;
      min-height: 64px;
      margin: 0 auto;
      padding: var(--space-2) var(--space-4);
    }
    a {
      background-image: none;
    }
    .brand {
      display: inline-flex;
      align-items: center;
      gap: var(--space-2);
      margin-right: auto;
      font-family: var(--font-display);
      font-size: 1.3rem;
      font-weight: 800;
      letter-spacing: -0.03em;
      color: var(--text);
    }
    .mark {
      width: 30px;
      height: 30px;
    }
    .mark-bg {
      fill: var(--primary);
    }
    .mark-back {
      fill: var(--primary-soft);
      opacity: 0.75;
    }
    .mark-card {
      fill: var(--surface);
    }
    .mark-swipe {
      stroke: var(--marker);
      stroke-width: 7;
      stroke-linecap: round;
    }
    .sections {
      display: flex;
      align-items: center;
      gap: var(--space-1);
    }
    .sections a,
    .account a:not(.button) {
      padding: var(--space-2) var(--space-2);
      font-weight: 600;
      color: var(--muted);
      border-radius: var(--radius-sm);
      transition: color var(--dur-fast) var(--ease-out);
    }
    .sections a:hover,
    .account a:not(.button):hover {
      color: var(--text);
    }
    /* The current section is marked with the highlighter. */
    .sections a.active,
    .account a.active {
      color: var(--text);
      background-image: linear-gradient(
        100deg,
        transparent 0.3em,
        var(--marker-band) 0.45em,
        var(--marker-band) calc(100% - 0.45em),
        transparent calc(100% - 0.3em)
      );
      background-repeat: no-repeat;
      background-size: 100% 0.6em;
      background-position: 0 62%;
    }
    .account {
      display: flex;
      align-items: center;
      gap: var(--space-2);
    }
    .user {
      padding-left: var(--space-3);
      font-weight: 700;
      color: var(--text);
      border-left: 1px solid var(--border);
    }
    .register {
      min-height: 38px;
      padding-block: 0.35rem;
    }
    .language select {
      width: auto;
      min-height: 36px;
      padding: var(--space-1) var(--space-1) var(--space-1) var(--space-2);
      font-size: var(--text-sm);
      font-weight: 700;
    }
    .theme-toggle {
      width: 40px;
      height: 40px;
      padding: 0;
      border-radius: var(--radius);
    }
    .install {
      min-height: 36px;
      padding: var(--space-1) var(--space-3);
      font-size: var(--text-sm);
    }
    @media (max-width: 719px) {
      .navbar {
        gap: var(--space-1);
        padding-bottom: 0;
      }
      .account {
        gap: var(--space-1);
      }
      .theme-toggle {
        width: 36px;
      }
      .brand {
        font-size: 1.15rem;
      }
      .user {
        display: none;
      }
      .register {
        padding-inline: var(--space-3);
      }
      .account a:not(.button) {
        padding-inline: var(--space-1);
      }
      .logout {
        width: 40px;
        height: 40px;
        padding: 0;
      }
      .install {
        width: 40px;
        height: 40px;
        min-height: 0;
        padding: 0;
      }
      .install-text,
      .logout-text {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip-path: inset(50%);
        white-space: nowrap;
      }
      /* Logged out, with the language switch, there is no room for the wordmark on a phone;
         the logo link keeps it as its name for screen readers. */
      .crowded .wordmark {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip-path: inset(50%);
        white-space: nowrap;
      }
      /* Sections move to their own scrollable row under the brand. */
      .sections {
        order: 3;
        width: 100%;
        margin: 0 calc(-1 * var(--space-2));
        padding-bottom: var(--space-1);
        overflow-x: auto;
        scrollbar-width: none;
      }
      .sections a {
        flex: none;
      }
    }
  `,
  host: { class: 'navbar-host' },
})
export class Navbar {
  protected readonly auth = inject(AuthService);
  protected readonly theme = inject(ThemeService);
  protected readonly installer = inject(InstallPrompt);
  private readonly languageSync = inject(LanguageSync);
  protected readonly languages = LANGUAGES;
  protected readonly language = activeLanguage();
  protected readonly text = {
    toLight: $localize`Switch to light mode`,
    toDark: $localize`Switch to dark mode`,
    light: $localize`Light mode`,
    dark: $localize`Dark mode`,
  };

  protected changeLanguage(code: Language): void {
    this.languageSync.change(code);
  }
}
