<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Relations\BelongsTo;

final class TeamMember extends TenantModel
{
    protected $fillable = [];

    /** @return BelongsTo<Team, $this> */
    public function team(): BelongsTo
    {
        return $this->belongsTo(Team::class);
    }
}

