<?php

namespace App\Models;

use App\Services\TenantContext;
use Illuminate\Database\Eloquent\Model;
use LogicException;

abstract class TenantModel extends Model
{
    protected $connection = 'tenant';

    public function getConnectionName()
    {
        if (! app(TenantContext::class)->active()
            || config('database.default') === 'tenant'
            || ! is_array(config('database.connections.tenant'))) {
            throw new LogicException('Contexto operacional individual indisponível.');
        }

        return 'tenant';
    }
}

