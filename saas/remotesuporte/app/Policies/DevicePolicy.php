<?php

namespace App\Policies;

use App\Enums\TenantPermission;
use App\Models\User;
use App\Services\TenantAuthorizationService;

final class DevicePolicy
{
    public function viewAny(User $user): bool
    {
        return (bool) $user->is_active && app(TenantAuthorizationService::class)->allows($user, TenantPermission::InventoryView);
    }

    public function create(User $user): bool
    {
        return (bool) $user->is_active && app(TenantAuthorizationService::class)->allows($user, TenantPermission::InventoryManage);
    }
}

