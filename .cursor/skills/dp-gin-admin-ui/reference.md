# Gin admin UI — templates and verification

## Dual menu links (`mymodule.links.menu.yml`)

```yaml
# Classic admin tree (breadcrumbs / Navigation-off).
entity.example_item.collection:
  title: Examples
  description: 'Manage example items.'
  route_name: entity.example_item.collection
  parent: system.admin_content
  weight: -5

# Gin + core Navigation sidebar (content menu).
navigation.example_item:
  title: Examples
  description: 'Manage example items.'
  route_name: entity.example_item.collection
  menu_name: content
  weight: -5
  options:
    icon:
      pack_id: navigation
      icon_id: pencil
```

Rebuild menu plugins after edits: `drush cr` (and `plugin.manager.menu.link` rebuild if needed).

## Library definition (`mymodule.libraries.yml`)

```yaml
admin:
  version: 1.0.0
  css:
    theme:
      css/mymodule-admin.css: { weight: 100 }
```

Attach:

```php
$build['#attached']['library'][] = 'mymodule/admin';
// or on a form:
$form['#attached']['library'][] = 'mymodule/admin';
```

Confirm discovery:

```bash
drush php:eval 'var_export(\Drupal::service("library.discovery")->getLibraryByName("mymodule", "admin"));'
```

Must return an array, not `false`.

## Horizontal status / filter nav CSS

```css
.mymodule-status-nav ul.mymodule-status-nav__list {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  margin: 0;
  margin-inline: 0;
  padding: 0;
  padding-inline-start: 0;
  list-style: none;
  list-style-type: none;
  border-bottom: 1px solid var(--gin-border-color, #d3d4d9);
}
.mymodule-status-nav ul.mymodule-status-nav__list > li {
  display: flex;
  margin: 0;
  padding: 0;
  list-style: none;
}
.mymodule-status-nav .mymodule-status-nav__link {
  display: inline-flex;
  padding: 0.6rem 1rem;
  text-decoration: none;
  white-space: nowrap;
  border-bottom: 3px solid transparent;
  margin-bottom: -1px;
}
.mymodule-status-nav .mymodule-status-nav__link.is-active {
  font-weight: 700;
  border-bottom-color: var(--gin-color-primary, #003ecc);
  color: var(--gin-color-primary, #003ecc);
}
@media (max-width: 600px) {
  .mymodule-status-nav ul.mymodule-status-nav__list {
    flex-wrap: nowrap;
    overflow-x: auto;
  }
}
```

Prefer a plain `<ul class="...__list">` of links over `item_list` if Claro list chrome fights the layout.

## Role permissions (example)

```yaml
permissions:
  - 'access navigation'
  - 'access toolbar'
  - 'manage example'
  - 'view the administration theme'
```

Dependencies on the role config should include `navigation`, `toolbar`, and the providing module.

## Verify as non-admin

```bash
drush cr
drush php:eval '\Drupal::service("asset.css.collection_optimizer")->deleteAll();'
# One-time login as the manager role, then:
curl -sk -b jar -c jar "$ULI_URL" -o /dev/null
curl -sk -b jar -c jar "https://example.test/admin" | rg -n "Examples|/admin/content/example"
# Confirm CSS rules landed in an aggregate:
curl -sk "https://example.test/admin" | rg -o '/sites/default/files/css/[^"]+' 
# fetch those files and rg 'mymodule-status-nav'
```

Also switch account in PHP and dump the `content` menu tree with `checkAccess` if the link is missing.
