<?php

namespace App\Policies;

use App\Enums\TenantPermission;
use App\Models\User;
use App\Services\TenantAuthorizationService;

final class TeamPolicy
{
    public function viewAny(User $user): bool
    {
        return (bool) $user->is_active && app(TenantAuthorizationService::class)->allows($user, TenantPermission::TeamView);
    }

    public function create(User $user): bool
    {
        return (bool) $user->is_active && app(TenantAuthorizationService::class)->allows($user, TenantPermission::TeamManage);
    }
}

