<?php

namespace App\Http\Controllers;

use App\Models\Device;
use App\Models\RustDeskIntegration;
use App\Services\RustDeskDeviceLinkService;
use App\Services\TenantConnectionService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;

final class RustDeskDeviceLinkController extends Controller
{
    private function connect(TenantConnectionService $connection): void
    {
        try {
            $connection->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
    }

    public function options(TenantConnectionService $connection): JsonResponse
    {
        Gate::authorize('create', Device::class);
        $this->connect($connection);

        $ready = Schema::connection('tenant')->hasColumns('devices', ['rustdesk_integration_id', 'rustdesk_device_id']);

        return response()->json([
            'available' => $ready,
            'message' => $ready ? null : 'Vinculação RustDesk aguardando atualização controlada do banco individual.',
            'integrations' => $ready
                ? RustDeskIntegration::query()->where('status', 'active')->orderBy('name')->get(['id', 'name', 'edition', 'id_server'])
                : [],
        ])->header('Cache-Control', 'private, no-store');
    }

    public function update(Request $request, string $customer, string $device, TenantConnectionService $connection, RustDeskDeviceLinkService $links): JsonResponse
    {
        Gate::authorize('create', Device::class);
        $validated = $request->validate([
            'rustdesk_integration_id' => ['present', 'nullable', 'integer', 'min:1'],
            'rustdesk_device_id' => ['present', 'nullable', 'string', 'max:80'],
        ]);
        $this->connect($connection);
        if (! Schema::connection('tenant')->hasColumns('devices', ['rustdesk_integration_id', 'rustdesk_device_id'])) {
            return response()->json(['message' => 'Vinculação RustDesk aguardando atualização controlada do banco individual.'], 503)
                ->header('Cache-Control', 'private, no-store');
        }

        $updated = $links->link((int) $customer, (int) $device, $validated['rustdesk_integration_id'], $validated['rustdesk_device_id']);

        return response()->json(['id' => $updated->id, 'rustdesk_integration_id' => $updated->getAttribute('rustdesk_integration_id'),
            'rustdesk_device_id' => $updated->getAttribute('rustdesk_device_id')])->header('Cache-Control', 'private, no-store');
    }
}

