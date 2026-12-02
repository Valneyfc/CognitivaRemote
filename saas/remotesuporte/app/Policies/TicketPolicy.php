<?php

namespace App\Policies;

use App\Enums\TenantPermission as Permission;
use App\Enums\TenantRole;
use App\Models\TenantMembership;
use App\Models\Ticket;
use App\Models\User;
use App\Services\CustomerMembershipService;
use App\Services\TenantAuthorizationService;
use App\Services\TenantContext;

final class TicketPolicy
{
    public function __construct(
        private readonly TenantAuthorizationService $authorization,
        private readonly TenantContext $context,
        private readonly CustomerMembershipService $customers,
    ) {}

    private function allows(User $user, Permission $permission): bool
    {
        return (bool) $user->is_active && $this->authorization->allows($user, $permission);
    }

    private function membershipId(User $user): ?int
    {
        if (! $this->context->active() || $this->context->userId() !== (int) $user->id) {
            return null;
        }
        $id = TenantMembership::query()->where('tenant_id', $this->context->tenant()->id)
            ->where('user_id', $user->id)->where('is_active', true)
            ->where('role', $this->context->role()->value)->value('id');

        return $id === null ? null : (int) $id;
    }

    public function viewAny(User $user): bool
    {
        return $this->allows($user, Permission::TicketsViewAll)
            || $this->allows($user, Permission::TicketsViewAssigned)
            || $this->allows($user, Permission::TicketsViewOwn);
    }

    public function view(User $user, Ticket $ticket): bool
    {
        if ($this->allows($user, Permission::TicketsViewAll)) {
            return true;
        }
        $id = $this->membershipId($user);
        if ($this->context->role() === TenantRole::Customer) {
            $customerId = $this->customers->currentCustomerId($user);

            return $customerId !== null && $id !== null && $this->allows($user, Permission::TicketsViewOwn)
                && (int) $ticket->customer_id === $customerId && (int) $ticket->requester_membership_id === $id;
        }

        return $id !== null && (
            ($this->allows($user, Permission::TicketsViewAssigned) && (int) $ticket->assigned_membership_id === $id)
            || ($this->allows($user, Permission::TicketsViewOwn) && (int) $ticket->requester_membership_id === $id)
        );
    }

    public function create(User $user): bool
    {
        if (! $this->allows($user, Permission::TicketsCreate) || $this->membershipId($user) === null) {
            return false;
        }
        if ($this->context->role() !== TenantRole::Customer) {
            return true;
        }

        return config('database.connections.tenant') !== null
            && $this->customers->currentCustomerId($user) !== null;
    }

    public function assign(User $user, Ticket $ticket): bool
    {
        return $this->allows($user, Permission::TicketsAssign) && $this->view($user, $ticket);
    }

    public function update(User $user, Ticket $ticket): bool
    {
        if ($this->allows($user, Permission::TicketsUpdateAll)) {
            return $this->view($user, $ticket);
        }
        $id = $this->membershipId($user);

        return $id !== null && $this->allows($user, Permission::TicketsUpdateAssigned)
            && (int) $ticket->assigned_membership_id === $id;
    }

    public function rate(User $user, Ticket $ticket): bool
    {
        return $this->context->active() && $this->context->role() === TenantRole::Customer
            && $this->view($user, $ticket);
    }

    public function manageCategories(User $user): bool
    {
        return $this->allows($user,Permission::SettingsManage);
    }
}

