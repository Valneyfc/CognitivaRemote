<?php

namespace App\Http\Controllers;

use App\Enums\TenantRole;
use App\Services\DirectRemoteAccessService;
use App\Services\KnownRemoteIdDirectoryService;
use App\Services\RustDeskInventoryHttpService;
use App\Services\RustDeskInventoryConfigurationService;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Inertia\Inertia;
use Inertia\Response;

final class DirectRemoteAccessController extends Controller
{
    public function __construct(
        private readonly DirectRemoteAccessService $remote,
        private readonly TenantConnectionService $connection,
    ) {}

    public function page(TenantContext $context): Response
    {
        $this->remote->authorize();

        return Inertia::render('DirectRemoteAccess', app(\App\Services\TenantWorkspaceProps::class)->forContext($context));
    }

    public function directory(Request $request, KnownRemoteIdDirectoryService $directory): JsonResponse
    {
        $this->remote->authorize();
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:120'],
            'page' => ['sometimes', 'integer', 'min:1', 'max:100000'],
        ]);
        $this->connect();

        return response()->json($directory->list($filters['search'] ?? '', (int) ($filters['page'] ?? 1)))
            ->header('Cache-Control', 'private, no-store');
    }

    public function importHistory(int $server, KnownRemoteIdDirectoryService $directory): JsonResponse
    {
        $this->remote->authorize();
        abort_unless(app(TenantContext::class)->hasRole(TenantRole::Admin, TenantRole::Supervisor), 403);
        $this->connect();

        return response()->json($directory->history($server))
            ->header('Cache-Control', 'private, no-store');
    }

    public function saveDirectoryEntry(Request $request, KnownRemoteIdDirectoryService $directory): JsonResponse
    {
        $this->remote->authorize();
        $input = $request->validate([
            'rustdesk_integration_id' => ['required', 'integer', 'min:1'],
            'rustdesk_device_id' => ['required', 'string', 'min:3', 'max:80'],
            'label' => ['required', 'string', 'min:2', 'max:120'],
        ]);
        $this->connect();

        return response()->json($directory->save($input), 201)
            ->header('Cache-Control', 'private, no-store');
    }

    public function importDirectoryEntries(Request $request, KnownRemoteIdDirectoryService $directory): JsonResponse
    {
        $this->remote->authorize();
        $input = $request->validate([
            'rustdesk_integration_id' => ['required', 'integer', 'min:1'],
            'entries' => ['required', 'array', 'min:1', 'max:100'],
            'entries.*.id' => ['required', 'string', 'min:3', 'max:80'],
            'entries.*.label' => ['required', 'string', 'min:2', 'max:120'],
        ]);
        $this->connect();

        return response()->json($directory->importBatch(
            (int) $input['rustdesk_integration_id'], $input['entries'],
        ))->header('Cache-Control', 'private, no-store');
    }

    public function previewInventory(Request $request, RustDeskInventoryHttpService $inventory): JsonResponse
    {
        $this->remote->authorize();
        $input = $request->validate([
            'rustdesk_integration_id' => ['required', 'integer', 'min:1'],
            'after' => ['nullable', 'string', 'min:3', 'max:80', 'regex:/\A[A-Za-z0-9_-]{3,80}\z/D'],
        ]);
        $context = app(TenantContext::class);
        abort_unless($context->hasRole(TenantRole::Admin, TenantRole::Supervisor), 403);
        $configured = config('rustdesk_inventory');
        abort_unless(is_array($configured) && ($configured['enabled'] ?? false) === true, 503, 'Integração não configurada.');
        abort_unless(RustDeskInventoryHttpService::approved($configured, (int) $context->tenant()->id, (int) $input['rustdesk_integration_id']), 403);
        $this->connect();

        return response()->json($inventory->preview((int) $input['rustdesk_integration_id'], $input['after'] ?? null))
            ->header('Cache-Control', 'private, no-store');
    }

    public function inventoryConfig(int $server, RustDeskInventoryConfigurationService $configuration): JsonResponse
    {
        $this->remote->authorize();
        $this->connect();

        return response()->json($configuration->metadata($server))->header('Cache-Control', 'private, no-store');
    }

    public function saveInventoryConfig(Request $request, int $server, RustDeskInventoryConfigurationService $configuration): JsonResponse
    {
        $this->remote->authorize();
        abort_unless(app(TenantContext::class)->hasRole(TenantRole::Admin), 403);
        $input = $request->validate([
            'endpoint' => ['required', 'string', 'max:255'],
            'token' => ['required', 'string', 'min:32', 'max:512'],
        ]);
        $this->connect();

        return response()->json($configuration->save($server, $input))->header('Cache-Control', 'private, no-store');
    }

    public function deleteInventoryConfig(int $server, RustDeskInventoryConfigurationService $configuration): JsonResponse
    {
        $this->remote->authorize();
        abort_unless(app(TenantContext::class)->hasRole(TenantRole::Admin), 403);
        $this->connect();

        return response()->json($configuration->remove($server))->header('Cache-Control', 'private, no-store');
    }

    public function removeDirectoryEntry(int $server, string $remoteId, KnownRemoteIdDirectoryService $directory): JsonResponse
    {
        $this->remote->authorize();
        $this->connect();

        return response()->json($directory->remove($server, $remoteId))
            ->header('Cache-Control', 'private, no-store');
    }

    public function servers(): JsonResponse
    {
        $this->remote->authorize();
        $this->connect();

        return response()->json(['integrations' => $this->remote->servers()])
            ->header('Cache-Control', 'private, no-store');
    }

    public function prepareKnownId(Request $request): JsonResponse
    {
        $this->remote->authorize();
        $input = $request->validate([
            'rustdesk_integration_id' => ['required', 'integer', 'min:1'],
            'rustdesk_device_id' => ['required', 'string', 'min:3', 'max:80'],
        ]);
        $this->connect();

        return response()->json($this->remote->prepareKnownId(
            (int) $input['rustdesk_integration_id'], (string) $input['rustdesk_device_id'],
        ))->header('Cache-Control', 'private, no-store');
    }

    public function index(Request $request): JsonResponse
    {
        $this->remote->authorize();
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $this->connect();

        return response()->json($this->remote->devices(
            $filters['search'] ?? '', (int) ($filters['page'] ?? 1),
        ))->header('Cache-Control', 'private, no-store');
    }

    public function prepare(int $device): JsonResponse
    {
        $this->remote->authorize();
        $this->connect();

        return response()->json($this->remote->prepare($device))
            ->header('Cache-Control', 'private, no-store');
    }

    private function connect(): void
    {
        try {
            $this->connection->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
    }
}

