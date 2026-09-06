---
name: dp-config-sync
description: >-
  Manages Drupal configuration sync, schema, state, and settings.php overrides
  (cim/cex, config/install, secrets). Use when importing or exporting Drupal
  config, adding module default config, choosing config vs state vs env, or
  wiring mail/DSN overrides.
---

# Drupal config sync

Docs: [Configuration API](https://www.drupal.org/docs/drupal-apis/configuration-api).

## What goes where

| Store | Use for |
|-------|---------|
| Config sync (`config/sync`, `config/install`) | Roles, fields, views, module settings **without secrets** |
| State API | Volatile or environment-local prose (e.g. editable privacy draft) |
| `settings.php` `$config[...]` / env | Secrets, DSNs, per-lab From addresses, transport mode |
| `.env` (gitignored) | Credentials fed into Compose / settings |

Never commit API tokens, SMTP passwords, or real enquiry PII.

## Module defaults

1. Ship non-secret defaults under `config/install/<name>.yml`.
2. Add `config/schema/<module>.schema.yml` for typed config.
3. On existing sites: `drush cim -y` (or partial) after pulling YAML — do **not** `site:install` over a live DB.

## Commands

```bash
drush cex -y    # export active → sync (review before commit)
drush cim -y    # import sync → active
drush cget system.site
drush cset example.settings some.key value -y
```

After Compose `cex` as `www-data`, host edits may need `chown` on `config/sync` before git.

## Overrides vs sync

Active config can be overridden in `settings.php`:

```php
$config['system.mail']['interface'] = ['default' => 'symfony_mailer'];
$config['system.mail']['mailer_dsn'] = [/* from getenv — not committed */];
```

Overrides win at runtime; exporting will still show storage values unless you manage that carefully. Keep secrets **only** in env/overrides.

## Role / dependency YAML

Exported roles that grant module permissions must list the module under `dependencies.module`. Missing dependencies break `cim` on fresh installs.

## Related skills

- Settings forms: `dp-routing-forms`
- Entities (content, not config entities): `dp-content-entity`
- Mail DSN / Drush URI (deferred skill name): `dp-mail-transport` when written
