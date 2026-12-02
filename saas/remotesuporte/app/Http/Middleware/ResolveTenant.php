<?php

namespace App\Http\Middleware;

use App\Enums\SubscriberStatus;
use App\Enums\TenantStatus;
use App\Models\TenantMembership;
use App\Models\User;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

final class ResolveTenant
{
    public function __construct(
        private readonly TenantContext $context,
        private readonly TenantConnectionService $connections,
    ) {}

    public function handle(Request $request, Closure $next): Response
    {
        $user = $request->user();
        abort_unless($user instanceof User, 403);

        // O valor de sessão é somente uma seleção; o vínculo é revalidado a cada requisição.
        $selected = $request->session()->get('tenant_id');
        if ($selected !== null) {
            abort_unless(is_int($selected) && $selected > 0, 403);
        }

        $query = $user->tenants()
            ->wherePivot('is_active', true)
            ->whereIn('tenants.status', [TenantStatus::Ready->value, TenantStatus::Maintenance->value])
            ->whereHas('subscriber', function ($query) {
                $query->where(function ($query) {
                    $query->where('status', SubscriberStatus::Active->value)
                        ->orWhere(function ($query) {
                            $query->where('status', SubscriberStatus::Trial->value)
                                ->whereDate('trial_ends_at', '>=', now('America/Fortaleza')->toDateString());
                        });
                });
            });

        if ($selected !== null) {
            $query->where('tenants.id', $selected);
        }

        $matches = $query->limit(2)->get();
        // Se houver mais de uma associação elegível, exigir seleção explícita validada.
        abort_unless($matches->count() === 1, 403);
        $tenant = $matches->first();
        $membership = $tenant->pivot;
        abort_unless($membership instanceof TenantMembership, 403);
        $role = $membership->role;
        abort_unless($tenant->database_name === $tenant->expectedDatabaseName(), 403);
        abort_if($tenant->status === TenantStatus::Maintenance, 503, 'Ambiente temporariamente em manutenção.');

        $this->context->activate($tenant, $role, (int) $user->getKey());

        try {
            // A conexão física é aberta explicitamente pelos serviços operacionais.
            // O banco default permanece central.
            return $next($request);
        } finally {
            try {
                $this->connections->close();
            } finally {
                $this->context->clear();
            }
        }
    }
}

