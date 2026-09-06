---
name: dp-content-entity
description: >-
  Defines Drupal 11 custom content entities with PHP attributes, base fields,
  access handlers, and link templates. Use when creating a content entity,
  private lead/enquiry storage, EntityChangedInterface, or collection/canonical
  admin routes for custom entities.
---

# Drupal content entities (D11)

Docs: [Entity API](https://www.drupal.org/docs/drupal-apis/entity-api). Prefer **PHP attributes** (`#[ContentEntityType]`) on Drupal 11; annotations are legacy.

## Skeleton

```php
#[ContentEntityType(
  id: 'example_item',
  label: new TranslatableMarkup('Example item'),
  handlers: [
    'access' => ExampleAccessControlHandler::class,
    'form' => ['delete' => ContentEntityDeleteForm::class],
  ],
  base_table: 'example_item',
  admin_permission: 'administer example_item',
  entity_keys: ['id' => 'id', 'uuid' => 'uuid', 'label' => 'title'],
  links: [
    'canonical' => '/admin/content/example/{example_item}',
    'delete-form' => '/admin/content/example/{example_item}/delete',
    'collection' => '/admin/content/example',
  ],
  internal: TRUE, // omit/false if the entity should be generally discoverable
)]
final class ExampleItem extends ContentEntityBase implements EntityChangedInterface {
  use EntityChangedTrait;
  // baseFieldDefinitions() ...
}
```

Define matching routes (`_entity_access`, `_form`, collection controller) — see `dp-routing-forms`.

## Base fields

- Use `BaseFieldDefinition::create(...)` in `baseFieldDefinitions()`.
- Provide `created` / `changed` when you need timestamps.
- **PostgreSQL:** some column values arrive as strings — cast before `gmdate()` / arithmetic: `(int) $entity->get('created')->value`.

## EntityChangedInterface (required for `getChangedTime()`)

`ContentEntityBase` does **not** implement `getChangedTime()` by itself.

If code calls `$entity->getChangedTime()` (optimistic concurrency, forms):

1. `implements EntityChangedInterface`
2. `use EntityChangedTrait;`
3. Define a `changed` base field (`BaseFieldDefinition::create('changed')`)

Missing the interface → fatal error on the entity form even if the `changed` column exists.

## Access

- `admin_permission` on the entity type is the broad admin gate.
- Custom handler: `AccessResult::allowedIfHasPermissions($account, ['manage x', 'administer x'], 'OR')` for view/update; restrict delete to administer if needed.
- Collection routes often use `_permission`; canonical uses `_entity_access`.

## Install / updates

- Schema from entity definitions via `drush updatedb` / entity updates as appropriate for the project.
- Do not invent raw SQL tables that diverge from field definitions.

## Related skills

- Routes for collection/canonical: `dp-routing-forms`
- Admin discovery links: `dp-adm-menu` + `dp-gin-admin-ui`
- Module layout: `dp-module-basics`
