<?php

namespace App\Http\Controllers;

use App\Services\TenantLogoService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\StreamedResponse;

final class TenantLogoController extends Controller
{
    public function __construct(private readonly TenantLogoService $logos) {}

    public function show(): StreamedResponse
    {
        return $this->logos->image();
    }

    public function store(Request $request): JsonResponse
    {
        return response()->json($this->logos->upload($request->file('logo')))
            ->header('Cache-Control', 'private, no-store');
    }

    public function destroy(): JsonResponse
    {
        return response()->json($this->logos->remove())
            ->header('Cache-Control', 'private, no-store');
    }
}

