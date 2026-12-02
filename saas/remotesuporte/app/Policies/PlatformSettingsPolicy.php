<?php

namespace App\Policies;

use App\Models\User;

final class PlatformSettingsPolicy
{
    public function manage(User $user): bool
    {
        return (bool) $user->is_platform_admin && ($user->is_active ?? true);
    }
}

