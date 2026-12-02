<?php

namespace App\Policies;

use App\Models\Tenant;
use App\Models\User;

final class TenantMembershipPolicy
{
    public function manage(User $user, Tenant $tenant): bool
    {
        return (bool) $user->is_platform_admin;
    }
}

