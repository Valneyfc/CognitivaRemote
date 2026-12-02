<?php

namespace App\Policies;

use App\Models\Tenant;
use App\Models\User;

class TenantPolicy
{
    public function viewAny(User $user): bool
    {
        return (bool) $user->is_platform_admin;
    }

    public function view(User $user, Tenant $tenant): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->viewAny($user);
    }

    public function provision(User $user, Tenant $tenant): bool
    {
        return (bool) $user->is_platform_admin && ($user->is_active ?? true);
    }

    public function delete(User $user, Tenant $tenant): bool
    {
        return false;
    }
}

