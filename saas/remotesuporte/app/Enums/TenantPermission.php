<?php

namespace App\Enums;

enum TenantPermission: string
{
    case Dashboard = 'dashboard.view';
    case CustomersView = 'customers.view';
    case CustomersManage = 'customers.manage';
    case BranchesManage = 'branches.manage';
    case TeamView = 'team.view';
    case TeamManage = 'team.manage';
    case InventoryView = 'inventory.view';
    case InventoryManage = 'inventory.manage';
    case TicketsCreate = 'tickets.create';
    case TicketsViewAll = 'tickets.view-all';
    case TicketsViewAssigned = 'tickets.view-assigned';
    case TicketsViewOwn = 'tickets.view-own';
    case TicketsAssign = 'tickets.assign';
    case TicketsUpdateAssigned = 'tickets.update-assigned';
    case TicketsUpdateAll = 'tickets.update-all';
    case ReportsView = 'reports.view';
    case SettingsManage = 'settings.manage';
}

