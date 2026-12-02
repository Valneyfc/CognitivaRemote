<?php

namespace App\Http\Controllers;

use App\Models\User;
use App\Services\MfaService;
use App\Services\MfaPolicy;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\ValidationException;
use Inertia\Inertia;
use Symfony\Component\HttpFoundation\Response;

final class MfaController extends Controller
{
    private function available(): bool
    {
        return Schema::hasColumns('users', ['mfa_secret', 'mfa_recovery_codes', 'mfa_last_step', 'mfa_session_version'])
            && Schema::hasTable('audit_logs');
    }

    public function setup(Request $request, MfaService $mfa): Response
    {
        abort_unless($this->available(), 503, 'A estrutura MFA ainda não foi aplicada.');
        /** @var User $user */
        $user = $request->user();
        $enabled = $mfa->enabled($user);
        $secret = null;
        if (! $enabled && $request->session()->has('mfa.setup')) {
            $secret = Crypt::decryptString($request->session()->get('mfa.setup'));
        }
        $codes = $request->session()->pull('mfa.recovery_display', []);
        $response = Inertia::render('MfaSetup', [
            'enabled' => $enabled,
            'required' => app(MfaPolicy::class)->requiredForUser($user),
            'status' => $request->session()->get('mfa_status'),
            'secret' => $secret,
            'provisioningUri' => $secret ? 'otpauth://totp/'.rawurlencode('Cognitiva Remote Support:'.$user->email)
                .'?secret='.$secret.'&issuer='.rawurlencode('Cognitiva Remote Support').'&algorithm=SHA1&digits=6&period=30' : null,
            'recoveryCodes' => $codes,
        ])->toResponse($request);
        $response->headers->set('Cache-Control', 'private, no-store');
        $response->headers->set('Referrer-Policy', 'no-referrer');

        return $response;
    }

    public function prepare(Request $request, MfaService $mfa): RedirectResponse
    {
        abort_unless($this->available(), 503);
        abort_if($mfa->enabled($request->user()), 422, 'MFA já habilitado.');
        $request->session()->put('mfa.setup', Crypt::encryptString($mfa->generateSecret()));

        return to_route('account.mfa.setup');
    }

    public function activate(Request $request, MfaService $mfa): RedirectResponse
    {
        abort_unless($this->available(), 503);
        $input = $request->validate([
            'password' => ['required', 'string'],
            'code' => ['required', 'digits:6'],
        ]);
        /** @var User $user */
        $user = $request->user();
        if (! Hash::check($input['password'], $user->password)) {
            throw ValidationException::withMessages(['password' => 'Senha inválida.']);
        }
        $encrypted = $request->session()->get('mfa.setup');
        abort_unless(is_string($encrypted), 422, 'Inicie a configuração novamente.');
        $codes = $mfa->activate($user, Crypt::decryptString($encrypted), $input['code']);
        $request->session()->forget('mfa.setup');
        $request->session()->put('mfa.session_version', $user->fresh()->mfa_session_version);
        $request->session()->flash('mfa.recovery_display', $codes);

        return to_route('account.mfa.setup');
    }

    public function regenerate(Request $request, MfaService $mfa): RedirectResponse
    {
        abort_unless($this->available(), 503);
        $data = $request->validate([
            'password' => ['required', 'string', 'max:1024'],
            'code' => ['required', 'string', 'max:40'],
        ]);
        /** @var User $user */
        $user = $request->user();
        if (! Hash::check($data['password'], $user->password)) {
            throw ValidationException::withMessages(['password' => 'Senha inválida.']);
        }
        $codes = $mfa->regenerateRecoveryCodes($user, $data['code']);
        if ($codes === null) {
            throw ValidationException::withMessages(['code' => 'Código inválido ou expirado.']);
        }
        $request->session()->put('mfa.session_version', $user->fresh()->mfa_session_version);
        $request->session()->flash('mfa.recovery_display', $codes);

        return to_route('account.mfa.setup');
    }

    public function disable(Request $request, MfaService $mfa): RedirectResponse
    {
        abort_unless($this->available(), 503);
        $input = $request->validate([
            'password' => ['required', 'string'],
            'code' => ['required', 'string', 'max:40'],
        ]);
        /** @var User $user */
        $user = $request->user();
        if (! Hash::check($input['password'], $user->password)) {
            throw ValidationException::withMessages(['password' => 'Senha inválida.']);
        }
        if (app(MfaPolicy::class)->requiredForUser($user)) {
            throw ValidationException::withMessages(['code' => 'O segundo fator é obrigatório para seu perfil.']);
        }
        if (! $mfa->disable($user, $input['code'])) {
            throw ValidationException::withMessages(['code' => 'Código inválido.']);
        }

        $request->session()->put('mfa.session_version', $user->fresh()->mfa_session_version);

        return to_route('account.mfa.setup')->with('mfa_status', 'MFA desabilitado.');
    }

    public function challenge(Request $request): Response
    {
        if ($request->user()) {
            return to_route('account');
        }
        $id = $request->session()->get('mfa.pending_user');
        $issued = $request->session()->get('mfa.pending_at');
        if (! is_int($id) || ! is_int($issued) || time() - $issued > 300) {
            $request->session()->forget(['mfa.pending_user', 'mfa.pending_at', 'mfa.pending_version']);
            return to_route('login');
        }

        $response = Inertia::render('MfaChallenge')->toResponse($request);
        $response->headers->set('Cache-Control', 'private, no-store');
        $response->headers->set('Referrer-Policy', 'no-referrer');

        return $response;
    }

    public function verify(Request $request, MfaService $mfa): RedirectResponse
    {
        $input = $request->validate(['code' => ['required', 'string', 'max:40']]);
        $id = $request->session()->get('mfa.pending_user');
        $issued = $request->session()->get('mfa.pending_at');
        if (! is_int($id) || ! is_int($issued) || time() - $issued > 300 || ! $this->available()) {
            $request->session()->forget(['mfa.pending_user', 'mfa.pending_at', 'mfa.pending_version']);
            return to_route('login');
        }
        $user = User::query()->find($id);
        $version = $request->session()->get('mfa.pending_version');
        if (! $user || ! $user->is_active || ! is_string($version)
            || ! hash_equals((string) $user->mfa_session_version, $version)) {
            $request->session()->forget(['mfa.pending_user', 'mfa.pending_at', 'mfa.pending_version']);
            return to_route('login');
        }
        if (! $mfa->verify($user, $input['code'])) {
            throw ValidationException::withMessages(['code' => 'Código inválido ou expirado.']);
        }
        $request->session()->forget(['mfa.pending_user', 'mfa.pending_at', 'mfa.pending_version']);
        Auth::login($user);
        $request->session()->regenerate();
        $request->session()->put('mfa.session_version', $user->fresh()->mfa_session_version);

        return to_route('account');
    }
}

