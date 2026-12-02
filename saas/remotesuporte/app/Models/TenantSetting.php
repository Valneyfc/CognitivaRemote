<?php

namespace App\Models;

/**
 * @property array<string, mixed>|null $settings
 */
final class TenantSetting extends TenantModel
{
    protected $table = 'tenant_settings';

    protected $guarded = ['*'];

    protected function casts(): array
    {
        return ['settings' => 'array'];
    }
}

