<section class="seccion" id="contacto">
<div class="envoltura">
<div class="cab-sec">
<div class="eti">お問い合わせ</div>
<h2>お問い合わせ</h2>
<p>ご質問、不具合、購読に関するご相談はこちらから。通常、数日以内にメールでお返事します。</p>
</div>
<form class="contacto" id="form-contacto">
<div class="rejilla-contacto">
<label><span>お名前（任意）</span><input autocomplete="name" maxlength="80" name="nombre"/></label>
<label><span>メールアドレス</span><input autocomplete="email" maxlength="120" name="correo" required="" type="email"/></label>
</div>
<label><span>種類</span>
<select name="tipo">
<option value="pregunta">質問</option>
<option value="error">不具合・エラー</option>
<option value="suscripcion">購読・AIコード</option>
<option value="otro">その他</option>
</select></label>
<label><span>メッセージ</span>
<textarea maxlength="3000" minlength="10" name="mensaje" required="" rows="6"></textarea></label>
<div aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden"><label>Web <input autocomplete="off" name="web" tabindex="-1"/></label></div>
<label class="casilla"><input name="privacidad" required="" type="checkbox"/>
<span><a href="/privacy/">プライバシーポリシー</a> <span>を読み、返信のためにメールアドレスを使うことに同意します。</span></span></label>
<div><button class="boton prim" id="contacto-enviar" type="submit"><span>送信する</span></button></div>
<p aria-live="polite" id="contacto-estado" role="status" style="margin:0"></p>
</form>
</div>
</section>
