---
name: dp-routing-forms
description: >-
  Implements Drupal routing, controllers, Form API, and permissions
  (routing.yml, FormBase, ConfigFormBase, permissions.yml). Use when adding
  Drupal admin or public pages, forms, routes, access checks, or custom
  permissions.
---

# Drupal routing and forms

Docs: [Routing](https://www.drupal.org/docs/drupal-apis/routing-system), [Form API](https://www.drupal.org/docs/drupal-apis/form-api), [Menu / links](https://www.drupal.org/docs/drupal-apis/menu-api/providing-module-defined-menu-links).

## Route skeleton

`<module>.routing.yml`:

```yaml
example.settings:
  path: '/admin/config/system/example'
  defaults:
    _form: '\Drupal\example\Form\SettingsForm'
    _title: 'Example settings'
  requirements:
    _permission: 'administer example'
  options:
    _admin_route: true
```

Common defaults:

| Key | Use |
|-----|-----|
| `_controller` | Class::method returning a render array |
| `_form` | Form class |
| `_entity_form` / `_entity_list` | Entity handlers |
| `_permission` | Single perm, or `a+b` for OR |
| `_entity_access` | e.g. `example.view` |
| `options.no_cache: true` | Private/PII or per-user forms |

## Forms

- **FormBase** — ephemeral / non-config forms.
- **ConfigFormBase** — implement `getEditableConfigNames()`; save via `$this->config('example.settings')`.
- Validate in `validateForm()`; mutate + messenger + redirect in `submitForm()`.
- Set `$form['#cache']['max-age'] = 0` (and/or kill page cache) when tokens or auth-specific UI must not be cached.

## Permissions

`<module>.permissions.yml`:

```yaml
administer example:
  title: 'Administer example'
  restrict access: true
manage example:
  title: 'Manage example records'
```

Wire roles in config (`user.role.*.yml`) with module dependencies listed.

## Access and cache footguns

- Rendered links with `#access` must bubble permission/user cache contexts (or use `AccessResult` objects).
- Theme preprocess that builds auth chrome (Edit / Leads / Log out) needs `user` / `user.permissions` contexts.
- `_admin_route: true` selects the admin theme (Gin/Claro); front theme templates do not wrap these pages.

## Related skills

- Module skeleton: `dp-module-basics`
- Classic admin menu parent: `dp-adm-menu`
- Gin Navigation sidebar: `dp-gin-admin-ui`
- Config forms + sync: `dp-config-sync`
