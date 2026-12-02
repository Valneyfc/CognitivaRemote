<?php

namespace App\Http\Controllers;

use App\Enums\TenantPermission;
use App\Enums\TenantRole;
use App\Models\TenantSettingAudit;
use App\Models\User;
use App\Services\TenantAuthorizationService;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use App\Services\TenantWorkspaceProps;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

final class TenantOperationAuditController extends Controller
{
    private const ACTIONS = [
        'device.created', 'device.updated', 'device.deleted',
        'rustdesk.device_link', 'rustdesk.created',
        'rustdesk.updated', 'rustdesk.deleted',
        'customer.created', 'customer.updated', 'customer.deleted',
        'branch.created', 'branch.updated', 'branch.deleted',
        'contact.created', 'contact.updated', 'contact.deleted',
        'team.created', 'team.updated', 'team.deleted',
        'team.member_added', 'team.member_removed',
        'ticket_category.created',
        'device_category.created', 'device_category.updated', 'device_category.deleted',
        'remote_directory.created', 'remote_directory.imported', 'remote_directory.deleted',
        'inventory_source.saved', 'inventory_source.removed',
    ];

    // Do not expose arbitrary JSON from historical preferences or future events.
    private const SAFE_FIELDS = [
        'id', 'device_id', 'customer_id', 'category_id', 'branch_id',
        'is_active', 'integration_id', 'has_remote_id', 'status', 'edition',
        'is_primary', 'team_id', 'membership_id', 'count',
    ];

    public function index(
        Request $request,
        TenantContext $context,
        TenantAuthorizationService $authorization,
        TenantConnectionService $connections,
    ): Response {
        $user = $request->user();
        abort_unless($user instanceof User && $context->role() === TenantRole::Admin
            && $authorization->allows($user, TenantPermission::SettingsManage), 403);

        $validated = $request->validate([
            'action' => ['nullable', Rule::in(self::ACTIONS)],
            'actor_id' => ['nullable', 'integer', 'min:1'],
            'from' => ['nullable', 'date_format:Y-m-d'],
            'to' => ['nullable', 'date_format:Y-m-d', 'after_or_equal:from'],
            'page' => ['nullable', 'integer', 'min:1'],
        ]);
        $filters = array_replace([
            'action' => '', 'actor_id' => '', 'from' => '', 'to' => '',
        ], array_intersect_key($validated, array_flip(['action', 'actor_id', 'from', 'to'])));

        try {
            $connections->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }

        if (! Schema::connection('tenant')->hasTable('tenant_setting_audits')) {
            return Inertia::render('TenantOperationAudits', [
                ...app(TenantWorkspaceProps::class)->forContext($context),
                'available' => false,
                'filters' => $filters,
                'actions' => self::ACTIONS,
                'logs' => null,
            ]);
        }

        $logs = TenantSettingAudit::query()
            ->whereIn('action', self::ACTIONS)
            ->when($filters['action'], fn ($q, $v) => $q->where('action', $v))
            ->when($filters['actor_id'], fn ($q, $v) => $q->where('actor_user_id', $v))
            ->when($filters['from'], fn ($q, $v) => $q->whereDate('created_at', '>=', $v))
            ->when($filters['to'], fn ($q, $v) => $q->whereDate('created_at', '<=', $v))
            ->orderByDesc('id')->paginate(20, [
                'id', 'actor_user_id', 'action', 'before', 'after', 'created_at',
            ])->withQueryString();

        // Actor identities exist only in the central database. Never JOIN
        // central tables using the dynamic tenant connection.
        $ids = $logs->getCollection()->pluck('actor_user_id')->filter()->unique();
        $names = User::query()->whereIn('id', $ids)->pluck('name', 'id');

        $logs->through(function (TenantSettingAudit $entry) use ($names): array {
            $filtered = static fn (?array $data): array => array_intersect_key(
                $data ?? [], array_flip(self::SAFE_FIELDS)
            );

            return [
                'id' => (int) $entry->id,
                'actor_user_id' => (int) $entry->actor_user_id,
                'actor_name' => $names->get($entry->actor_user_id),
                'action' => $entry->action,
                'before' => $filtered($entry->before),
                'after' => $filtered($entry->after),
                'created_at' => $entry->created_at?->toIso8601String(),
            ];
        });

        return Inertia::render('TenantOperationAudits', [
            ...app(TenantWorkspaceProps::class)->forContext($context),
            'available' => true,
            'filters' => $filters,
            'actions' => self::ACTIONS,
            'logs' => $logs,
        ]);
    }
}

