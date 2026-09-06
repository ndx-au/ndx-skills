---
name: dp-gin-admin-ui
description: >-
  Extends Drupal admin UI under Gin with core Navigation: content-menu sidebar
  links, libraries.yml keys, admin CSS, and role permissions (access
  navigation). Use when adding Gin sidebar items, fixing missing admin menu
  links, vertical bullet lists instead of navbars, or module CSS that does not
  load in Gin.
---

# Gin + Navigation admin UI

Use when the site runs **Gin** with core **Navigation** (Drupal 10.3+/11). Classic-only menus: `dp-adm-menu`. Copy-paste templates and verify commands: [reference.md](reference.md).

## Hard rules

1. **Gin sidebar ≠ classic `admin` menu.** Navigation renders the separate **`content`** menu (see core `NavigationContentLinks`). Links with only `parent: system.admin_content` do **not** appear as Gin sidebar items.
2. **Dual-write menu links:** keep a classic `parent: system.admin_*` link for breadcrumbs/legacy, **and** add a link with `menu_name: content` (often id `navigation.<module>`).
3. **Roles need Navigation access:** grant `access navigation` (and usually `access toolbar`) plus the feature permission. `view the administration theme` alone is not enough.
4. **`libraries.yml` key is bare:** `admin:` → library id `mymodule/admin`. A key named `mymodule.admin:` makes `library.discovery` return **false** and CSS never loads.
5. **Attach CSS on the page root** (`#attached` on the controller build / form), not only nested children you hope will bubble.
6. **After CSS/library changes:** `drush cr`, clear CSS aggregates, hard-refresh. Confirm selectors exist inside `/sites/default/files/css/css_*.css`.
7. **Claro/Gin `ul` defaults** look like vertical bullet lists. Horizontal status/filter bars need flex + reset `margin-inline` / `list-style` (see reference).
8. **Verify as the target role** (`drush uli --name=...`), not only uid 1.

## Minimal workflow

```text
Route + permission
  → links.menu.yml classic parent
  → links.menu.yml menu_name: content (+ optional icon)
  → role: access navigation, access toolbar, feature perm
  → libraries.yml admin: + CSS
  → #attached library on listing/form
  → cr + purge aggregates + curl as role
```

## Icons (optional)

```yaml
options:
  icon:
    pack_id: navigation
    icon_id: pencil
```

## Do not

- Assume Toolbar “Content” dropdown children show in Gin’s new sidebar.
- Name library keys with a `module.` prefix.
- Ship admin CSS without checking the aggregate (source file present ≠ loaded).

## Related skills

- Classic parents / Toolbar: `dp-adm-menu`
- Routes and permissions: `dp-routing-forms`
- Module skeleton: `dp-module-basics`
