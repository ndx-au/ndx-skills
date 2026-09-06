---
name: dp-adm-menu
description: >-
  Adds Drupal classic admin menu links under system.admin_* parents for Toolbar
  and breadcrumbs. Use when placing items in the traditional admin menu tree,
  dual-writing with Gin Navigation, or when core Navigation is disabled.
---

# Classic admin menu (`dp-adm-`)

Docs: [Providing module-defined menu links](https://www.drupal.org/docs/drupal-apis/menu-api/providing-module-defined-menu-links).

If **Gin + core Navigation** are enabled and you need a **sidebar** entry, also follow **`dp-gin-admin-ui`**. Classic parents alone will not populate Gin’s Content sidebar.

## Link YAML

`<module>.links.menu.yml`:

```yaml
example.collection:
  title: 'Examples'
  description: 'Manage example items.'
  route_name: entity.example_item.collection
  parent: system.admin_content
  weight: 0
```

### Common parents

| Parent plugin id | Area |
|------------------|------|
| `system.admin_content` | Content |
| `system.admin_structure` | Structure |
| `system.admin_config` | Configuration (top) |
| `system.admin_config_system` | Configuration → System |
| `system.admin_config_development` | Configuration → Development |
| `system.admin_reports` | Reports |

Find parents by searching core/contrib `*.links.menu.yml` for the route you see in the UI.

## Permissions that affect visibility

Menu tree access hides links the user cannot open. Typical grants:

- `access administration pages` — reach `/admin`
- `access content overview` — Content section
- Feature permission matching the route (`_permission` / entity access)
- `access toolbar` — see the Toolbar at all

With Navigation enabled, managers also need `access navigation` (see `dp-gin-admin-ui`).

## Dual-write pattern

Ship **both**:

1. Classic `parent: system.admin_*` (this skill).
2. `menu_name: content` link for Gin sidebar (`dp-gin-admin-ui`).

Same `route_name`; different plugin ids (e.g. `entity.example.collection` vs `navigation.example`).

## When classic-only is enough

- Navigation module disabled.
- Link only needs to appear under Content/Config in the old Toolbar dropdown.
- Local tasks / actions on an existing admin route (prefer `*.links.task.yml` / `*.links.action.yml`).

## Related skills

- Gin sidebar: `dp-gin-admin-ui`
- Routes: `dp-routing-forms`
- Module basics: `dp-module-basics`
