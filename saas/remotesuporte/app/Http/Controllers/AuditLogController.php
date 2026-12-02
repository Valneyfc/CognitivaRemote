<?php

namespace App\Http\Controllers;

use App\Models\AuditLog;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class AuditLogController extends Controller
{
    public function index(Request $request): Response
    {
        Gate::authorize('viewAny', AuditLog::class);
        $entities = ['Plan', 'Subscriber', 'Subscription', 'Invoice', 'Payment', 'Tenant', 'TenantMembership', 'User', 'PlatformSetting'];
        $actions = ['created', 'updated', 'deleted', 'restored'];
        $data = $request->validate([
            'entity' => ['nullable', Rule::in($entities)],
            'action' => ['nullable', Rule::in($actions)],
            'actor_id' => ['nullable', 'integer', 'min:1'],
            'entity_id' => ['nullable', 'integer', 'min:1'],
            'from' => ['nullable', 'date_format:Y-m-d'],
            'to' => ['nullable', 'date_format:Y-m-d', 'after_or_equal:from'],
        ]);
        $filters = array_replace(['entity' => '', 'action' => '', 'actor_id' => '', 'entity_id' => '', 'from' => '', 'to' => ''], $data);
        $available = Schema::hasTable('audit_logs');
        $logs = $available ? AuditLog::query()
            ->with('actor:id,name')
            ->when($filters['entity'], fn ($q, $v) => $q->where('entity_type', $v))
            ->when($filters['action'], fn ($q, $v) => $q->where('action', $v))
            ->when($filters['actor_id'], fn ($q, $v) => $q->where('actor_id', $v))
            ->when($filters['entity_id'], fn ($q, $v) => $q->where('entity_id', $v))
            ->when($filters['from'], fn ($q, $v) => $q->whereDate('created_at', '>=', $v))
            ->when($filters['to'], fn ($q, $v) => $q->whereDate('created_at', '<=', $v))
            ->orderByDesc('id')->paginate(20)->withQueryString() : null;

        return Inertia::render('AuditLogs', compact('available', 'filters', 'logs', 'entities', 'actions'));
    }
}

