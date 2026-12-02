<?php

namespace App\Policies;

use App\Models\Plan;
use App\Models\User;

class PlanPolicy
{
    public function viewAny(User $user): bool
    {
        return (bool) $user->is_platform_admin;
    }

    public function view(User $user, Plan $plan): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->viewAny($user);
    }

    public function update(User $user, Plan $plan): bool
    {
        return $this->viewAny($user);
    }

    public function delete(User $user, Plan $plan): bool
    {
        return $this->viewAny($user);
    }

    public function restore(User $user, Plan $plan): bool
    {
        return $this->viewAny($user);
    }

    public function forceDelete(User $user, Plan $plan): bool
    {
        return false;
    }
}

