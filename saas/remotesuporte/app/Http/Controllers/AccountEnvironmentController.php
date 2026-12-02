<?php

namespace App\Http\Controllers;

use App\Enums\SubscriberStatus;
use App\Enums\TenantStatus;
use App\Models\Tenant;
use App\Models\User;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Schema;
use Inertia\Inertia;
use Inertia\Response;

final class AccountEnvironmentController extends Controller
{
    public function index(Request $request): Response
    {
        /** @var User $user */
        $user = $request->user();
        abort_unless($user instanceof User && $user->is_active, 403, 'Conta inativa.');
        $tenants = $this->eligibleTenants($user);
        $selected = $request->session()->get('tenant_id');
        // Uma seleção anterior pode deixar de ser elegível. Mantemos o ID
        // até nova escolha explícita; nunca alternar automaticamente de empresa.
        $selectionUnavailable = $selected !== null
            && (! is_int($selected) || ! $tenants->contains('id', $selected));

        return Inertia::render('Account', [
            'name' => $user->name,
            'platformAdmin' => (bool) $user->is_platform_admin,
            'mfaAvailable' => Schema::hasColumns('users', ['mfa_secret', 'mfa_recovery_codes', 'mfa_last_step', 'mfa_session_version'])
                && Schema::hasTable('audit_logs'),
            'selectionUnavailable' => $selectionUnavailable,
            'environments' => $tenants->map(fn (Tenant $tenant): array => [
                'id' => (int) $tenant->id,
                'name' => (string) $tenant->subscriber->legal_name,
                'role' => $tenant->pivot->role->value,
                'selected' => $selected === (int) $tenant->id,
            ])->values()->all(),
        ]);
    }

    public function select(Request $request, int $tenant): RedirectResponse
    {
        /** @var User $user */
        $user = $request->user();
        abort_unless($user instanceof User && $user->is_active, 403, 'Conta inativa.');
        $eligible = $this->eligibleTenants($user)->firstWhere('id', $tenant);
        abort_unless($eligible instanceof Tenant, 403, 'Ambiente indisponível para esta conta.');

        $request->session()->put('tenant_id', (int) $eligible->id);
        // Rotaciona o identificador de sessão após mudança explícita de
        // contexto, preservando os dados de autenticação já validados.
        $request->session()->regenerate();

        return to_route('tenant.dashboard');
    }

    private function eligibleTenants(User $user): \Illuminate\Database\Eloquent\Collection
    {
        return $user->tenants()
            ->with('subscriber:id,legal_name,status,trial_ends_at')
            ->wherePivot('is_active', true)
            ->where('tenants.status', TenantStatus::Ready->value)
            ->whereHas('subscriber', function ($query): void {
                $query->where(function ($q): void {
                    $q->where('status', SubscriberStatus::Active->value)
                        ->orWhere(function ($trial): void {
                            $trial->where('status', SubscriberStatus::Trial->value)
                                ->whereDate('trial_ends_at', '>=', now('America/Fortaleza')->toDateString());
                        });
                });
            })
            ->orderBy('tenants.id')
            ->get()
            ->filter(fn (Tenant $tenant): bool => $tenant->database_name === $tenant->expectedDatabaseName())
            ->values();
    }
}

