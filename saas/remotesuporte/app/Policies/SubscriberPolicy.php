<?php

namespace App\Policies;

use App\Models\Subscriber;
use App\Models\User;

class SubscriberPolicy
{
    public function viewAny(User $user): bool
    {
        return (bool) $user->is_platform_admin;
    }

    public function view(User $user, Subscriber $subscriber): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->viewAny($user);
    }

    public function update(User $user, Subscriber $subscriber): bool
    {
        return $this->viewAny($user);
    }

    public function delete(User $user, Subscriber $subscriber): bool
    {
        return false;
    }

    public function forceDelete(User $user, Subscriber $subscriber): bool
    {
        return false;
    }
}

