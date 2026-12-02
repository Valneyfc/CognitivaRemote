<?php

namespace App\Policies;

use App\Models\RustDeskIntegration;
use App\Models\User;

class RustDeskIntegrationPolicy
{
    public function viewAny(User $user): bool
    {
        return $user->can('tenant.settings.manage');
    }

    public function view(
        User $user,
        RustDeskIntegration $integration
    ): bool {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->viewAny($user);
    }

    public function update(
        User $user,
        RustDeskIntegration $integration
    ): bool {
        return $this->viewAny($user);
    }

    public function delete(
        User $user,
        RustDeskIntegration $integration
    ): bool {
        return $this->viewAny($user);
    }
}

