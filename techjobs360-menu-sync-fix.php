<?php
/**
 * Plugin Name: TechJobs360 Menu Sync Fix
 * Description: Astra's header builder treats the mobile off-canvas drawer as its own menu location ("mobile_menu" / "Off-Canvas Menu"), separate from the desktop "Primary Menu" location. If they're assigned different WordPress menus in Appearance -> Menus, desktop and mobile show different nav items. This forces the mobile drawer to always mirror whatever menu is assigned to Primary Menu, so the two never drift again.
 * Version: 1.0.0
 * Author: TechJobs360
 */

if (!defined('ABSPATH')) exit;

add_filter('wp_nav_menu_args', 'tj360_sync_mobile_menu_to_primary', 20);
function tj360_sync_mobile_menu_to_primary($args) {
    if (empty($args['theme_location']) || $args['theme_location'] !== 'mobile_menu') {
        return $args;
    }

    $locations = get_nav_menu_locations();
    if (empty($locations['primary'])) {
        return $args;
    }

    $primary_menu = wp_get_nav_menu_object($locations['primary']);
    if ($primary_menu) {
        $args['menu'] = $primary_menu;
    }

    return $args;
}
