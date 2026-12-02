<?php

namespace App\Policies;

use App\Models\Payment;
use App\Models\User;

class PaymentPolicy
{
    public function viewAny(User $user): bool
    {
        return (bool) $user->is_platform_admin;
    }

    public function view(User $user, Payment $payment): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->viewAny($user);
    }

    public function refund(User $user, Payment $payment): bool
    {
        return $this->viewAny($user);
    }

    public function delete(User $user, Payment $payment): bool
    {
        return false;
    }
}

