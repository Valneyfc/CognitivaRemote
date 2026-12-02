<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

/**
 * @property array<string, mixed>|null $settings
 */
final class PlatformSetting extends Model
{
    protected $guarded = ['*'];

    protected function casts(): array
    {
        return ['settings' => 'array'];
    }
}

