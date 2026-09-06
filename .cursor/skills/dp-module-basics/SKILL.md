---
name: dp-module-basics
description: >-
  Scaffolds and enables Drupal 11 custom modules (info.yml, PSR-4 src/,
  dependencies, Drush enable, cache rebuild). Use when creating a Drupal
  module, adding a custom module under web/modules/custom, or enabling
  module code for the first time.
---

# Drupal module basics

Prefer Drupal 11 idioms. Official overview: [Creating modules](https://www.drupal.org/docs/develop/creating-modules).

## Checklist

1. Create `web/modules/custom/<machine_name>/` (or project equivalent).
2. Add `<machine_name>.info.yml` with `core_version_requirement: ^11`.
3. Put PHP under `src/` (PSR-4: `Drupal\<machine_name>\...`).
4. Declare real dependencies (`drupal:user`, etc.); avoid unused ones.
5. Enable: `drush en <machine_name> -y` (or export `core.extension` and `cim`).
6. Rebuild caches after structural YAML/PHP changes: `drush cr`.

## Minimal `info.yml`

```yaml
name: 'Example'
type: module
description: 'Short purpose.'
core_version_requirement: ^11
package: Custom
dependencies:
  - drupal:user
```

## Do

- Keep `.module` empty or tiny; prefer services (`*.services.yml`) and Hook attribute classes.
- Match machine name across folder, info.yml, namespaces, and route prefixes.
- After adding `*.libraries.yml`, `*.routing.yml`, or hook classes → `drush cr`.

## Do not

- Put business logic in procedural `.module` functions when a service fits.
- Use `core: 8.x` / obsolete keys; use `core_version_requirement`.
- Commit module code that assumes a theme exists for alter hooks that only run in modules.

## Related skills

- Routes/forms: `dp-routing-forms`
- Config install/schema: `dp-config-sync`
- Content entities: `dp-content-entity`
- Gin sidebar links: `dp-gin-admin-ui`
