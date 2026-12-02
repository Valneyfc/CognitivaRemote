<?php

namespace App\Http\Controllers;

use App\Http\Requests\UpdatePlatformSettingsRequest;
use App\Services\PlatformSettingsService;
use Illuminate\Http\RedirectResponse;
use Inertia\Inertia;
use Inertia\Response;

final class PlatformSettingsController extends Controller
{
    public function index(PlatformSettingsService $service): Response
    {
        return Inertia::render('PlatformSettings', [
            'settings' => $service->read(), 'available' => $service->available(),
        ]);
    }

    public function update(UpdatePlatformSettingsRequest $request, PlatformSettingsService $service): RedirectResponse
    {
        $service->update($request->validated());

        return to_route('admin.settings.index');
    }
}

