<section class="seccion" id="contacto">
<div class="envoltura">
<div class="cab-sec">
<div class="eti">Contato</div>
<h2>Fale com a gente</h2>
<p>Dúvidas, bugs ou problemas com a assinatura. Respondemos por e-mail, normalmente em alguns dias.</p>
</div>
<form class="contacto" id="form-contacto">
<div class="rejilla-contacto">
<label><span>Nome (opcional)</span><input autocomplete="name" maxlength="80" name="nombre"/></label>
<label><span>E-mail</span><input autocomplete="email" maxlength="120" name="correo" required="" type="email"/></label>
</div>
<label><span>Assunto</span>
<select name="tipo">
<option value="pregunta">Dúvida</option>
<option value="error">Bug ou erro</option>
<option value="suscripcion">Assinatura ou código de IA</option>
<option value="otro">Outro</option>
</select></label>
<label><span>Mensagem</span>
<textarea maxlength="3000" minlength="10" name="mensaje" required="" rows="6"></textarea></label>
<div aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden"><label>Web <input autocomplete="off" name="web" tabindex="-1"/></label></div>
<label class="casilla"><input name="privacidad" required="" type="checkbox"/>
<span><span>Li a</span> <a href="/privacy/">política de privacidade</a> <span>e aceito que usem meu e-mail para me responder.</span></span></label>
<div><button class="boton prim" id="contacto-enviar" type="submit"><span>Enviar mensagem</span></button></div>
<p aria-live="polite" id="contacto-estado" role="status" style="margin:0"></p>
</form>
</div>
</section>
