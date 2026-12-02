<?php

namespace App\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Schema;
use App\Models\User;
use App\Services\MfaService;
use Inertia\Inertia;
use Inertia\Response;

class SessionController extends Controller
{
    public function create(Request $request): Response
    {
        return Inertia::render('Login', ['status' => $request->session()->get('password_status')]);
    }

    public function store(Request $request): RedirectResponse
    {
        $credentials = $request->validate([
            'email' => ['required', 'email', 'max:254'],
            'password' => ['required', 'string', 'max:1024'],
        ]);

        if (Schema::hasColumn('users', 'is_active')) {
            $credentials['is_active'] = true;
        }

        // Every new password attempt invalidates any previous pending second factor.
        $request->session()->forget(['mfa.pending_user', 'mfa.pending_at', 'mfa.pending_version']);
        if (! Auth::validate($credentials)) {
            return back()->withErrors(['email' => 'Credenciais inválidas.']);
        }

        $account = User::query()->where('email', $credentials['email'])->first();
        $mfaAvailable = Schema::hasColumns('users', ['mfa_secret', 'mfa_recovery_codes', 'mfa_last_step', 'mfa_session_version']);
        if ($mfaAvailable && $account && app(MfaService::class)->enabled($account)) {
            // Password accepted, but no authenticated session until MFA succeeds.
            $request->session()->regenerate();
            $request->session()->put('mfa.pending_user', (int) $account->id);
            $request->session()->put('mfa.pending_at', time());
            $request->session()->put('mfa.pending_version', (string) ($account->mfa_session_version ?? ''));

            return redirect()->route('mfa.challenge');
        }

        if (! Auth::attempt($credentials)) {
            return back()->withErrors(['email' => 'Credenciais inválidas.']);
        }
        $request->session()->forget(['mfa.pending_user', 'mfa.pending_at', 'mfa.pending_version']);
        $request->session()->regenerate();
        if ($mfaAvailable && $account) {
            $request->session()->put('mfa.session_version', $account->mfa_session_version);
        }

        return redirect()->route('account');
    }

    public function destroy(Request $request): RedirectResponse
    {
        Auth::logout();
        $request->session()->invalidate();
        $request->session()->regenerateToken();

        return redirect()->route('login');
    }
}

