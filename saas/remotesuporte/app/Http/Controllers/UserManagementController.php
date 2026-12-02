<?php

namespace App\Http\Controllers;

use App\Http\Requests\StoreUserRequest;
use App\Http\Requests\UpdateUserRequest;
use App\Models\User;
use App\Services\UserManagementService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Illuminate\Support\Facades\Password;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class UserManagementController extends Controller
{
    public function index(Request $request): Response
    {
        Gate::authorize('platform.users.manage');
        $filters = array_replace(['search' => '', 'status' => '', 'type' => ''], $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::in(['active', 'inactive'])],
            'type' => ['nullable', Rule::in(['admin', 'user'])],
        ]));

        $hasStatus = Schema::hasColumn('users', 'is_active');
        $available = $hasStatus && Schema::hasTable('audit_logs');
        $columns = ['id', 'name', 'email', 'email_verified_at', 'is_platform_admin', 'created_at'];
        if ($hasStatus) {
            $columns[] = 'is_active';
        }

        $users = User::query()->select($columns)
            ->when($filters['search'], fn ($q, $v) => $q->where(fn ($s) => $s
                ->where('name', 'like', '%'.$v.'%')->orWhere('email', 'like', '%'.$v.'%')))
            ->when($hasStatus && $filters['status'], fn ($q) => $q->where('is_active', $filters['status'] === 'active'))
            ->when($filters['type'], fn ($q, $v) => $q->where('is_platform_admin', $v === 'admin'))
            ->orderBy('name')->orderBy('id')->paginate(20)->withQueryString();

        return Inertia::render('Users', [
            'users' => $users, 'filters' => $filters, 'available' => $available,
            'hasStatus' => $hasStatus, 'currentUserId' => $request->user()->id,
            'passwordSetupAvailable' => $available
                && Schema::hasTable(config('auth.passwords.users.table'))
                && Schema::hasTable('sessions'),
        ]);
    }

    public function store(StoreUserRequest $request, UserManagementService $service): RedirectResponse
    {
        $data = $request->validated();
        $service->save(null, $data['name'], $data['email'], (bool) $data['is_active'], (bool) $data['is_platform_admin']);

        return to_route('admin.users.index');
    }

    /**
     * Explicit, rate-limited invitation using the existing single-use reset broker.
     * No password or raw token is exposed to the administrator or stored in audit.
     */
    public function invite(User $user): RedirectResponse
    {
        Gate::authorize('platform.users.manage');
        abort_unless(Schema::hasColumn('users', 'is_active')
            && Schema::hasTable('audit_logs')
            && Schema::hasTable(config('auth.passwords.users.table'))
            && Schema::hasTable('sessions'), 503, 'Definição de senha indisponível.');
        abort_unless($user->is_active, 422, 'A conta deve estar ativa para receber instruções.');

        try {
            Password::broker('users')->sendResetLink([
                'email' => $user->email,
                'is_active' => true,
            ]);
        } catch (\Throwable $exception) {
            logger()->warning('Falha ao solicitar instruções de senha de conta.', [
                'exception_type' => $exception::class,
            ]);
        }

        // Do not reveal delivery status, token or recipient details in the response.
        return to_route('admin.users.index')->with('password_status',
            'Solicitação registrada. A entrega depende da configuração de e-mail.');
    }

    public function update(UpdateUserRequest $request, User $user, UserManagementService $service): RedirectResponse
    {
        $data = $request->validated();
        $service->save($user, $data['name'], $data['email'], (bool) $data['is_active'], (bool) $data['is_platform_admin']);

        return to_route('admin.users.index');
    }
}

