<?php

namespace App\Models;

use App\Enums\RustDeskEdition;
use App\Enums\RustDeskIntegrationStatus;
use Illuminate\Database\Eloquent\SoftDeletes;

class RustDeskIntegration extends TenantModel
{
    use SoftDeletes;

    protected $table = 'rustdesk_integrations';

    protected $fillable = [
        'name',
        'edition',
        'id_server',
        'relay_server',
        'public_key',
        'status',
        'notes',
    ];

    protected function casts(): array
    {
        return [
            'edition' => RustDeskEdition::class,
            'status' => RustDeskIntegrationStatus::class,
        ];
    }
}

