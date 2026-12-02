<?php

namespace App\Http\Controllers;

use App\Services\TenantBrandingService;
use App\Services\TenantConnectionService;
use App\Services\TenantSettingsService;
use App\Services\TicketMailOperationsService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

final class TenantSettingsController extends Controller
{
    public function __construct(
        private readonly TenantBrandingService $branding,
        private readonly TenantSettingsService $settings,
        private readonly TenantConnectionService $connections,
    ) {}

    private function json(array $data): JsonResponse
    {
        return response()->json($data)->header('Cache-Control', 'private, no-store');
    }

    private function connect(): void
    {
        $this->branding->authorize();
        try {
            $this->connections->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
    }

    public function presentation(): JsonResponse
    {
        try {
            $this->connections->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
        try {
            return $this->json($this->settings->presentation());
        } finally {
            $this->connections->close();
        }
    }

    public function branding(): JsonResponse
    {
        return $this->json($this->branding->view());
    }

    public function updateBranding(Request $request): JsonResponse
    {
        return $this->json($this->branding->update($request->all()));
    }

    public function mailOperations(TicketMailOperationsService $operations): JsonResponse
    {
        $this->branding->authorize();

        return $this->json($operations->inspect());
    }

    public function settings(): JsonResponse
    {
        $this->connect();
        try {
            return $this->json($this->settings->view());
        } finally {
            $this->connections->close();
        }
    }

    public function updateSettings(Request $request): JsonResponse
    {
        $this->connect();
        try {
            return $this->json($this->settings->update($request->all()));
        } finally {
            $this->connections->close();
        }
    }
}

