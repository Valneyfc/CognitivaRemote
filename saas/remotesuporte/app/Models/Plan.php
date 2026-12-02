<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\SoftDeletes;

/**
 * @property string $monthly_price
 * @property string $annual_price
 */
class Plan extends Model
{
    use SoftDeletes;

    protected $fillable = [
        'name', 'slug', 'description', 'monthly_price', 'annual_price',
        'max_customers', 'max_devices', 'max_technicians', 'trial_days',
        'white_label', 'is_active', 'sort_order',
    ];

    /** @return HasMany<Subscription, $this> */
    public function subscriptions(): HasMany
    {
        return $this->hasMany(Subscription::class);
    }

    protected function casts(): array
    {
        return [
            'monthly_price' => 'decimal:2',
            'annual_price' => 'decimal:2',
            'max_customers' => 'integer',
            'max_devices' => 'integer',
            'max_technicians' => 'integer',
            'trial_days' => 'integer',
            'white_label' => 'boolean',
            'is_active' => 'boolean',
            'sort_order' => 'integer',
        ];
    }
}

