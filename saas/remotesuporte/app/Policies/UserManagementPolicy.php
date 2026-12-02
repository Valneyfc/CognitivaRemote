<?php

namespace App\Policies;

use App\Models\User;

final class UserManagementPolicy
{
    public function manage(User $actor): bool
    {
        return (bool) $actor->is_platform_admin && ($actor->is_active ?? true);
    }
}

